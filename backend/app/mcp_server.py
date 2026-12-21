"""Intizom MCP (Model Context Protocol) server.

Remote rejimda `/api/mcp` manzilida stateless Streamable HTTP (`json_response=True`)
sifatida ishlaydi — bu Vercel serverless va Docker VPS ikkalasida ham barqaror.
Har bir so'rov `Authorization: Bearer itz_...` (yoki JWT) orqali autentifikatsiya qilinadi
va mavjud FastAPI router funksiyalarini qayta ishlatadi.
"""

from __future__ import annotations

import contextvars
import datetime as dt
import json
import os
from collections.abc import Callable
from typing import Any, Literal, TypeVar

from fastapi import HTTPException
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from .database import SessionLocal
from .deps import resolve_user_from_token
from .models import User
from .routers import auth, finance, focus, habits, notes, prayer, qaza, reminders, stats, tasks
from .schemas import (
    FinanceCategoryIn,
    FinanceCategoryPatch,
    FinanceColor,
    FinanceEntryIn,
    FinanceEntryPatch,
    FinanceKind,
    FocusIn,
    HabitBlockIn,
    HabitColor,
    HabitIn,
    HabitUpdate,
    NoteColor,
    NoteIn,
    NoteUpdate,
    Prayer,
    QazaAdjust,
    QazaPlanIn,
    QazaPrayer,
    TaskIn,
    TaskUpdate,
    TimeOfDay,
    UserUpdate,
)

T = TypeVar("T")

_current_user_id: contextvars.ContextVar[int | None] = contextvars.ContextVar(
    "intizom_mcp_user_id", default=None
)

# O'zbekiston (Toshkent) — UTC+5; JS getTimezoneOffset formatida -300
DEFAULT_TZ_OFFSET = -300
TASHKENT_TZ = dt.timezone(dt.timedelta(hours=5))

READ_ONLY = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)
MUTATE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
IDEMPOTENT = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)
DESTRUCTIVE = ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False)

mcp = MCPServer(
    name="intizom",
    title="Intizom",
    version="0.1.0",
    description="Intizom — kunlik reja, atom odatlar, namoz vaqtlari, qazo, fokus, qaydlar va moliya.",
    instructions=(
        "Sen foydalanuvchining shaxsiy Intizom yordamchisisisan. "
        "Kundalik reja va vazifalarni ko'rishda avval `get_today_overview` dan foydalan. "
        "Sanalar ISO formatda (`YYYY-MM-DD`), vaqtlar `HH:MM` (24 soatlik), "
        "moliya summalari so'mda butun son ko'rinishida beriladi. "
        "Foydalanuvchi o'zbek, rus yoki ingliz tilida yozsa, o'sha tilda javob ber."
    ),
)


def _today(value: dt.date | None = None) -> dt.date:
    if value is not None:
        return value
    return dt.datetime.now(TASHKENT_TZ).date()


def _serialize(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    return value


def _run(fn: Callable[[Session, User], T]) -> Any:
    user_id = _current_user_id.get()
    if user_id is None:
        raise ToolError("Avtorizatsiya talab qilinadi (Bearer API kalit yuboring).")
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if user is None or not user.is_active:
            raise ToolError("Foydalanuvchi topilmadi yoki bloklangan.")
        result = fn(db, user)
        return _serialize(result)
    except HTTPException as exc:
        raise ToolError(str(exc.detail)) from exc
    except ValidationError as exc:
        first = exc.errors()[0] if exc.errors() else {"msg": str(exc)}
        loc = ".".join(str(p) for p in first.get("loc", ()))
        msg = f"{loc}: {first.get('msg', str(exc))}" if loc else str(first.get("msg", exc))
        raise ToolError(msg) from exc
    finally:
        db.close()


def _text_to_tiptap(text: str) -> str:
    """Oddiy matnni Vue TipTap/ProseMirror JSON hujjatiga o'tkazadi."""
    lines = text.splitlines() or [""]
    paragraphs = [
        {"type": "paragraph", "content": [{"type": "text", "text": line}]}
        if line
        else {"type": "paragraph"}
        for line in lines
    ]
    return json.dumps({"type": "doc", "content": paragraphs}, ensure_ascii=False)


# ---------- Kunlik umumiy ko'rinish ----------


@mcp.tool(annotations=READ_ONLY)
def get_today_overview(
    date: dt.date | None = None,
    tz_offset_minutes: int = DEFAULT_TZ_OFFSET,
) -> dict[str, Any]:
    """Bir so'rovda kunlik to'liq holat: profil, vazifalar, odatlar, namoz (yoqilgan bo'lsa),
    fokus statistikasi va (yoqilgan bo'lsa) bugungi/oylik moliya xulosasi.
    """
    day = _today(date)

    def _op(db: Session, user: User) -> dict[str, Any]:
        month_start = day.replace(day=1)
        data: dict[str, Any] = {
            "date": day.isoformat(),
            "profile": {
                "name": user.name,
                "identity": user.identity,
                "prayer_mode": user.prayer_mode,
                "region": user.region,
                "show_finance": user.show_finance,
            },
            "tasks": [tasks.TaskOut.model_validate(t) for t in tasks.list_tasks(user=user, db=db, date=day)],
            "habits": habits.list_habits(user=user, db=db, date=day, today=day),
            "focus": focus.get_stats(user=user, db=db, today=day).today,
        }
        if user.prayer_mode:
            data["prayer"] = prayer.prayer_day(user=user, db=db, date=day)
        if user.show_finance:
            data["finance_today"] = finance.summary(user=user, db=db, start=day, end=day)
            data["finance_month"] = finance.summary(user=user, db=db, start=month_start, end=day)
        _ = tz_offset_minutes
        return data

    return _run(_op)


# ---------- Profil ----------


@mcp.tool(annotations=READ_ONLY)
def get_profile() -> dict[str, Any]:
    """Foydalanuvchi profili: ism, shaxsiyat maqsadi, namoz rejimi, hudud va menyu sozlamalari."""
    return _run(lambda db, user: auth.UserOut.model_validate(user))


@mcp.tool(annotations=MUTATE)
def update_profile(
    name: str | None = None,
    identity: str | None = None,
    prayer_mode: bool | None = None,
    region: str | None = None,
    show_stats: bool | None = None,
    show_finance: bool | None = None,
) -> dict[str, Any]:
    """Foydalanuvchi profilini yangilaydi. Faqat berilgan maydonlar o'zgaradi."""
    payload = {
        k: v
        for k, v in {
            "name": name,
            "identity": identity,
            "prayer_mode": prayer_mode,
            "region": region,
            "show_stats": show_stats,
            "show_finance": show_finance,
        }.items()
        if v is not None
    }
    return _run(lambda db, user: auth.UserOut.model_validate(auth.update_me(UserUpdate(**payload), user, db)))


# ---------- Vazifalar ----------


@mcp.tool(annotations=READ_ONLY)
def list_tasks(date: dt.date | None = None) -> list[dict[str, Any]]:
    """Berilgan kundagi (standart — bugun) barcha vazifalar ro'yxati."""
    day = _today(date)
    return _run(lambda db, user: [tasks.TaskOut.model_validate(t) for t in tasks.list_tasks(user, db, day)])


@mcp.tool(annotations=READ_ONLY)
def get_tasks_summary(start: dt.date, end: dt.date) -> list[dict[str, Any]]:
    """Sana oralig'ida (ko'pi bilan 62 kun) kunlar bo'yicha jami va bajarilgan vazifalar soni."""
    return _run(lambda db, user: tasks.tasks_summary(user, db, start, end))


@mcp.tool(annotations=MUTATE)
def create_task(
    title: str,
    date: dt.date | None = None,
    time: str | None = None,
    slot: Prayer | None = None,
    important: bool = False,
) -> dict[str, Any]:
    """Yangi vazifa qo'shadi. `time` — 'HH:MM', `slot` — namoz bo'lagi (fajr..isha)."""
    body = TaskIn(title=title, date=_today(date), time=time, slot=slot, important=important)
    return _run(lambda db, user: tasks.TaskOut.model_validate(tasks.create_task(body, user, db)))


@mcp.tool(annotations=MUTATE)
def update_task(
    task_id: int,
    title: str | None = None,
    date: dt.date | None = None,
    time: str | None = None,
    slot: Prayer | None = None,
    done: bool | None = None,
    important: bool | None = None,
    clear_time: bool = False,
    clear_slot: bool = False,
) -> dict[str, Any]:
    """Vazifani yangilaydi (bajarildi deb belgilash, ertaga ko'chirish, nom/vaqtni o'zgartirish)."""
    payload: dict[str, Any] = {}
    if title is not None:
        payload["title"] = title
    if date is not None:
        payload["date"] = date
    if clear_time:
        payload["time"] = None
    elif time is not None:
        payload["time"] = time
    if clear_slot:
        payload["slot"] = None
    elif slot is not None:
        payload["slot"] = slot
    if done is not None:
        payload["done"] = done
    if important is not None:
        payload["important"] = important
    return _run(
        lambda db, user: tasks.TaskOut.model_validate(
            tasks.update_task(task_id, TaskUpdate(**payload), user, db)
        )
    )


@mcp.tool(annotations=DESTRUCTIVE)
def delete_task(task_id: int) -> dict[str, Any]:
    """Vazifani butunlay o'chiradi."""
    return _run(lambda db, user: (tasks.delete_task(task_id, user, db), {"deleted": True, "id": task_id})[1])


# ---------- Odatlar ----------


@mcp.tool(annotations=READ_ONLY)
def list_habits(
    date: dt.date | None = None,
    include_archived: bool = False,
) -> list[dict[str, Any]]:
    """Foydalanuvchi odatlari, seriyalari (streak) va berilgan kunda bajarilganlik holati."""
    day = _today(date)
    return _run(
        lambda db, user: habits.list_habits(
            user=user, db=db, date=day, today=_today(), include_archived=include_archived
        )
    )


@mcp.tool(annotations=MUTATE)
def create_habit(
    name: str,
    icon: str = "✨",
    color: HabitColor = "sage",
    time_of_day: TimeOfDay = "anytime",
    days: list[int] | None = None,
    cue: str = "",
    two_minute: str = "",
    start_date: dt.date | None = None,
    block_start: str | None = None,
    block_minutes: int | None = None,
) -> dict[str, Any]:
    """Yangi odat yaratadi. `days`: 0=dushanba .. 6=yakshanba (standart: har kuni).
    `time_of_day`: morning | afternoon | evening | anytime | fajr | dhuhr | asr | maghrib | isha.
    """
    body = HabitIn(
        name=name,
        icon=icon,
        color=color,
        time_of_day=time_of_day,
        days=days if days is not None else list(range(7)),
        cue=cue,
        two_minute=two_minute,
        start_date=start_date or _today(),
        block_start=block_start,
        block_minutes=block_minutes,
    )
    return _run(lambda db, user: habits.create_habit(body, user, db))


@mcp.tool(annotations=MUTATE)
def update_habit(
    habit_id: int,
    name: str | None = None,
    icon: str | None = None,
    color: HabitColor | None = None,
    time_of_day: TimeOfDay | None = None,
    days: list[int] | None = None,
    cue: str | None = None,
    two_minute: str | None = None,
    archived: bool | None = None,
    block_start: str | None = None,
    block_minutes: int | None = None,
    clear_block: bool = False,
) -> dict[str, Any]:
    """Odatni tahrirlaydi yoki arxivlaydi."""
    payload: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("icon", icon),
        ("color", color),
        ("time_of_day", time_of_day),
        ("days", days),
        ("cue", cue),
        ("two_minute", two_minute),
        ("archived", archived),
    ):
        if v is not None:
            payload[k] = v
    if clear_block:
        payload["block_start"] = None
        payload["block_minutes"] = None
    else:
        if block_start is not None:
            payload["block_start"] = block_start
        if block_minutes is not None:
            payload["block_minutes"] = block_minutes
    return _run(lambda db, user: habits.update_habit(habit_id, HabitUpdate(**payload), user, db))


@mcp.tool(annotations=DESTRUCTIVE)
def delete_habit(habit_id: int) -> dict[str, Any]:
    """Odatni va uning barcha bajarilish tarixini o'chiradi."""
    return _run(lambda db, user: (habits.delete_habit(habit_id, user, db), {"deleted": True, "id": habit_id})[1])


@mcp.tool(annotations=IDEMPOTENT)
def mark_habit_done(habit_id: int, date: dt.date | None = None) -> dict[str, Any]:
    """Odatni berilgan kunda (standart — bugun) bajarilgan deb belgilaydi."""
    day = _today(date)
    return _run(lambda db, user: habits.mark_done(habit_id, day, user, db, today=_today()))


@mcp.tool(annotations=IDEMPOTENT)
def unmark_habit_done(habit_id: int, date: dt.date | None = None) -> dict[str, Any]:
    """Odatning berilgan kundagi bajarilganlik belgisini bekor qiladi."""
    day = _today(date)
    return _run(lambda db, user: habits.unmark_done(habit_id, day, user, db, today=_today()))


@mcp.tool(annotations=READ_ONLY)
def get_habit_logs(start: dt.date, end: dt.date) -> list[dict[str, Any]]:
    """Sana oralig'ida (ko'pi bilan 62 kun) odatlar bajarilgan kunlar ro'yxati."""
    return _run(lambda db, user: habits.range_logs(start, end, user, db))


@mcp.tool(annotations=IDEMPOTENT)
def move_habit_block(
    habit_id: int, date: dt.date, block_start: str, block_minutes: int
) -> dict[str, Any]:
    """Faqat bitta kun uchun odatning vaqt blokini siljitadi."""
    body = HabitBlockIn(block_start=block_start, block_minutes=block_minutes)
    return _run(lambda db, user: habits.move_block(habit_id, date, body, user, db, today=_today()))


@mcp.tool(annotations=IDEMPOTENT)
def reset_habit_block(habit_id: int, date: dt.date) -> dict[str, Any]:
    """Odatning berilgan kundagi vaqt blokini odatiy holatiga qaytaradi."""
    return _run(lambda db, user: habits.reset_block(habit_id, date, user, db, today=_today()))


# ---------- Statistika ----------


@mcp.tool(annotations=READ_ONLY)
def get_stats(today: dt.date | None = None, days: int = 112) -> dict[str, Any]:
    """Umumiy statistika: seriyalar, 30 kunlik o'rtacha foiz, issiqlik xaritasi, vazifa va namoz natijalari."""
    if not 7 <= days <= 371:
        raise ToolError("`days` 7 dan 371 gacha bo'lishi kerak")
    return _run(lambda db, user: stats.get_stats(user, db, today=_today(today), days=days))


# ---------- Namoz vaqtlari ----------


@mcp.tool(annotations=READ_ONLY)
def list_prayer_regions() -> list[dict[str, Any]]:
    """Namoz vaqtlari mavjud bo'lgan 14 ta hudud ro'yxati."""
    return _serialize(prayer.list_regions())


@mcp.tool(annotations=READ_ONLY)
def get_prayer_day(date: dt.date | None = None, region: str | None = None) -> dict[str, Any]:
    """Kun uchun namoz vaqtlari (kirish va jamoat) hamda o'qilgan namozlar."""
    return _run(lambda db, user: prayer.prayer_day(user, db, date=_today(date), region=region))


@mcp.tool(annotations=IDEMPOTENT)
def mark_prayer(prayer_name: Prayer, date: dt.date | None = None) -> dict[str, Any]:
    """Namozni (fajr | dhuhr | asr | maghrib | isha) o'qilgan deb belgilaydi."""
    day = _today(date)

    def _op(db: Session, user: User) -> Any:
        prayer.mark_prayer(day, prayer_name, user, db)
        return prayer.prayer_day(user, db, date=day)

    return _run(_op)


@mcp.tool(annotations=IDEMPOTENT)
def unmark_prayer(prayer_name: Prayer, date: dt.date | None = None) -> dict[str, Any]:
    """Namozning o'qilganlik belgisini olib tashlaydi."""
    day = _today(date)

    def _op(db: Session, user: User) -> Any:
        prayer.unmark_prayer(day, prayer_name, user, db)
        return prayer.prayer_day(user, db, date=day)

    return _run(_op)


# ---------- Qazo namozlar ----------


@mcp.tool(annotations=READ_ONLY)
def get_qaza(tz_offset_minutes: int = DEFAULT_TZ_OFFSET) -> dict[str, Any]:
    """Qazo namozlar hisobi va bugun/haftada o'qilgan qazolar soni."""
    return _run(lambda db, user: qaza.get_qaza(user, db, tz=tz_offset_minutes))


@mcp.tool(annotations=MUTATE)
def save_qaza_plan(
    mode: Literal["calc", "manual"],
    puberty_year: int | None = None,
    puberty_month: int | None = None,
    regular_year: int | None = None,
    regular_month: int | None = None,
    haid_days: int = 0,
    nifas_days: int = 0,
    include_witr: bool = True,
    counts: dict[QazaPrayer, int] | None = None,
    tz_offset_minutes: int = DEFAULT_TZ_OFFSET,
) -> dict[str, Any]:
    """Qazo namozlar rejasini saqlaydi (`calc` — yillardan hisoblash, `manual` — qo'lda son kiritish)."""
    body = QazaPlanIn(
        mode=mode,
        puberty_year=puberty_year,
        puberty_month=puberty_month,
        regular_year=regular_year,
        regular_month=regular_month,
        haid_days=haid_days,
        nifas_days=nifas_days,
        include_witr=include_witr,
        counts=counts or {},
    )
    return _run(lambda db, user: qaza.save_plan(body, user, db, tz=tz_offset_minutes))


@mcp.tool(annotations=MUTATE)
def adjust_qaza(
    prayer_name: QazaPrayer,
    kind: Literal["done", "added"],
    delta: int = 1,
    tz_offset_minutes: int = DEFAULT_TZ_OFFSET,
) -> dict[str, Any]:
    """Qazo namoz o'qilganini (`done`) yoki yangi qazo qo'shilganini (`added`) qayd qiladi."""
    body = QazaAdjust(kind=kind, delta=delta)
    return _run(lambda db, user: qaza.adjust(prayer_name, body, user, db, tz=tz_offset_minutes))


# ---------- Eslatmalar ----------


@mcp.tool(annotations=READ_ONLY)
def get_reminders(start: dt.date | None = None, days: int = 7) -> list[dict[str, Any]]:
    """Keyingi kunlar (1..14) uchun namoz vaqtlari va hali bajarilmagan odat/vazifalar."""
    if not 1 <= days <= 14:
        raise ToolError("`days` 1 dan 14 gacha bo'lishi kerak")
    return _run(lambda db, user: reminders.reminders(user, db, start=_today(start), days=days))


# ---------- Fokus (Pomodoro) ----------


@mcp.tool(annotations=READ_ONLY)
def get_focus_stats(today: dt.date | None = None) -> dict[str, Any]:
    """Fokus (pomodoro) statistikasi: bugun, hafta, oy va oxirgi sessiyalar."""
    return _run(lambda db, user: focus.get_stats(user, db, today=_today(today)))


@mcp.tool(annotations=MUTATE)
def log_focus_session(
    minutes: int,
    date: dt.date | None = None,
    started_at: dt.datetime | None = None,
    habit_id: int | None = None,
    task_id: int | None = None,
) -> dict[str, Any]:
    """Tugallangan fokus sessiyasini (1..180 daqiqa) saqlaydi."""
    now = dt.datetime.now(dt.timezone.utc)
    body = FocusIn(
        date=_today(date),
        started_at=started_at or (now - dt.timedelta(minutes=minutes)),
        minutes=minutes,
        habit_id=habit_id,
        task_id=task_id,
    )
    return _run(lambda db, user: focus.add_session(body, user, db))


@mcp.tool(annotations=DESTRUCTIVE)
def delete_focus_session(session_id: int) -> dict[str, Any]:
    """Fokus sessiyasini o'chiradi."""
    return _run(
        lambda db, user: (focus.delete_session(session_id, user, db), {"deleted": True, "id": session_id})[1]
    )


# ---------- Qaydlar (Notes) ----------


@mcp.tool(annotations=READ_ONLY)
def list_notes(
    q: str = "",
    color: NoteColor | None = None,
    archived: bool = False,
    checklist: bool = False,
) -> list[dict[str, Any]]:
    """Qaydlarni qidiradi va qisqa ko'rinishda qaytaradi."""
    return _run(
        lambda db, user: notes.list_notes(user, db, q=q, color=color, archived=archived, checklist=checklist)
    )


@mcp.tool(annotations=READ_ONLY)
def get_note(note_id: int) -> dict[str, Any]:
    """Bitta qaydning to'liq matnini qaytaradi."""
    return _run(lambda db, user: notes.NoteOut.model_validate(notes.get_note(note_id, user, db)))


@mcp.tool(annotations=MUTATE)
def create_note(
    title: str = "",
    text: str = "",
    color: NoteColor = "default",
    pinned: bool = False,
) -> dict[str, Any]:
    """Yangi qayd yaratadi. `text` oddiy matn sifatida beriladi."""
    body = NoteIn(
        title=title,
        content=_text_to_tiptap(text),
        content_text=text,
        color=color,
        pinned=pinned,
    )
    return _run(lambda db, user: notes.NoteOut.model_validate(notes.create_note(body, user, db)))


@mcp.tool(annotations=MUTATE)
def update_note(
    note_id: int,
    title: str | None = None,
    text: str | None = None,
    color: NoteColor | None = None,
    pinned: bool | None = None,
    archived: bool | None = None,
) -> dict[str, Any]:
    """Qaydni yangilaydi, qadaydi yoki arxivlaydi."""
    payload: dict[str, Any] = {}
    if title is not None:
        payload["title"] = title
    if text is not None:
        payload["content"] = _text_to_tiptap(text)
        payload["content_text"] = text
    if color is not None:
        payload["color"] = color
    if pinned is not None:
        payload["pinned"] = pinned
    if archived is not None:
        payload["archived"] = archived
    return _run(
        lambda db, user: notes.NoteOut.model_validate(
            notes.update_note(note_id, NoteUpdate(**payload), user, db)
        )
    )


@mcp.tool(annotations=DESTRUCTIVE)
def delete_note(note_id: int) -> dict[str, Any]:
    """Qaydni butunlay o'chiradi."""
    return _run(lambda db, user: (notes.delete_note(note_id, user, db), {"deleted": True, "id": note_id})[1])


# ---------- Moliya ----------


@mcp.tool(annotations=READ_ONLY)
def list_finance_categories() -> list[dict[str, Any]]:
    """Moliya kategoriyalari (xarajat va daromad). Birinchi chaqiruvda standartlari yaratiladi."""
    return _run(lambda db, user: finance.list_categories(user, db))


@mcp.tool(annotations=MUTATE)
def create_finance_category(
    kind: FinanceKind,
    name: str,
    icon: str = "",
    color: FinanceColor = "sage",
) -> dict[str, Any]:
    """Yangi moliya kategoriyasi qo'shadi (`kind`: expense | income)."""
    body = FinanceCategoryIn(kind=kind, name=name, icon=icon, color=color)
    return _run(lambda db, user: finance.add_category(body, user, db))


@mcp.tool(annotations=MUTATE)
def update_finance_category(
    category_id: int,
    name: str | None = None,
    icon: str | None = None,
    color: FinanceColor | None = None,
    archived: bool | None = None,
) -> dict[str, Any]:
    """Moliya kategoriyasini tahrirlaydi yoki arxivdan qaytaradi."""
    payload = {
        k: v
        for k, v in (("name", name), ("icon", icon), ("color", color), ("archived", archived))
        if v is not None
    }
    return _run(lambda db, user: finance.update_category(category_id, FinanceCategoryPatch(**payload), user, db))


@mcp.tool(annotations=DESTRUCTIVE)
def archive_finance_category(category_id: int) -> dict[str, Any]:
    """Moliya kategoriyasini arxivlaydi (eski yozuvlar saqlanib qoladi)."""
    return _run(
        lambda db, user: (
            finance.archive_category(category_id, user, db),
            {"archived": True, "id": category_id},
        )[1]
    )


@mcp.tool(annotations=READ_ONLY)
def list_finance_entries(start: dt.date, end: dt.date) -> list[dict[str, Any]]:
    """Sana oralig'idagi (ko'pi bilan 366 kun) barcha kirim va chiqimlar."""
    return _run(lambda db, user: finance.list_entries(user, db, start=start, end=end))


@mcp.tool(annotations=MUTATE)
def create_finance_entry(
    kind: FinanceKind,
    amount: int,
    date: dt.date | None = None,
    category_id: int | None = None,
    note: str = "",
) -> dict[str, Any]:
    """Yangi kirim (`income`) yoki chiqim (`expense`) qo'shadi. `amount` so'mda butun son."""
    body = FinanceEntryIn(kind=kind, amount=amount, category_id=category_id, date=_today(date), note=note)
    return _run(lambda db, user: finance.add_entry(body, user, db))


@mcp.tool(annotations=MUTATE)
def update_finance_entry(
    entry_id: int,
    kind: FinanceKind | None = None,
    amount: int | None = None,
    date: dt.date | None = None,
    category_id: int | None = None,
    note: str | None = None,
    clear_category: bool = False,
) -> dict[str, Any]:
    """Kirim/chiqim yozuvini tahrirlaydi."""
    payload: dict[str, Any] = {}
    if kind is not None:
        payload["kind"] = kind
    if amount is not None:
        payload["amount"] = amount
    if date is not None:
        payload["date"] = date
    if clear_category:
        payload["category_id"] = None
    elif category_id is not None:
        payload["category_id"] = category_id
    if note is not None:
        payload["note"] = note
    return _run(lambda db, user: finance.update_entry(entry_id, FinanceEntryPatch(**payload), user, db))


@mcp.tool(annotations=DESTRUCTIVE)
def delete_finance_entry(entry_id: int) -> dict[str, Any]:
    """Kirim/chiqim yozuvini o'chiradi."""
    return _run(
        lambda db, user: (finance.delete_entry(entry_id, user, db), {"deleted": True, "id": entry_id})[1]
    )


@mcp.tool(annotations=READ_ONLY)
def get_finance_summary(start: dt.date, end: dt.date) -> dict[str, Any]:
    """Davr bo'yicha daromad, xarajat, balans, kategoriyalar va oldingi davr bilan taqqoslash."""
    return _run(lambda db, user: finance.summary(user, db, start=start, end=end))


# ---------- Tayyor promptlar ----------


@mcp.prompt(name="daily_checkin", title="Kunlik reja tekshiruvi")
def daily_checkin() -> str:
    """Bugungi reja, odatlar va namoz vaqtlarini ko'rib chiqish."""
    return (
        "Avval `get_today_overview` tool'ini chaqir. "
        "Foydalanuvchiga bugungi eng muhim vazifalar, rejalashtirilgan odatlar "
        "va (yoqilgan bo'lsa) keyingi namoz vaqtini qisqa, tushunarli qilib ayt. "
        "Keyin yangi vazifa qo'shish yoki rejani tartiblashda yordam taklif qil."
    )


@mcp.prompt(name="evening_review", title="Kechki sarhisob")
def evening_review() -> str:
    """Kun yakuni: bajarilganlar, qolgan vazifalarni ertaga ko'chirish va xarajatlar."""
    return (
        "`get_today_overview` orqali bugungi holatni ko'r. "
        "Bajarilgan vazifa va odatlar uchun qisqa ruhlantir. "
        "Bajarilmagan vazifalarni sanab, qaysilarini bajarilgan deb belgilash yoki "
        "ertaga ko'chirish kerakligini so'ra. Agar moliya yoqilgan bo'lsa, "
        "bugungi yozilmagan xarajatlar bormi deb so'ra."
    )


# ---------- Stateless Streamable HTTP ASGI handler ----------


def _extract_bearer(scope: Scope) -> str | None:
    for key, value in scope.get("headers") or ():
        if key.lower() == b"authorization":
            text = value.decode("latin-1").strip()
            if text.lower().startswith("bearer "):
                token = text[7:].strip()
                return token or None
    return None


class McpAsgiApp:
    """`/api/mcp` uchun stateless Streamable HTTP ASGI endpoint.

    Har so'rovda yangi `StreamableHTTPSessionManager` ochib yopiladi — shu sababli
    Vercel serverless (lifespan bo'lmaganida ham) va ko'p martalik `TestClient`
    chaqiruvlarida muammosiz ishlaydi.
    """

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return

        raw_token = _extract_bearer(scope)
        if not raw_token:
            resp = JSONResponse(
                {"detail": "Authorization: Bearer <API_TOKEN> sarlavhasi talab qilinadi."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await resp(scope, receive, send)
            return

        db = SessionLocal()
        try:
            user = resolve_user_from_token(db, raw_token)
        finally:
            db.close()

        if user is None or not user.is_active:
            detail = (
                "Hisobingiz bloklangan. Administrator bilan bog'laning."
                if user is not None and not user.is_active
                else "API kalit noto'g'ri yoki sessiya tugagan."
            )
            resp = JSONResponse(
                {"detail": detail},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await resp(scope, receive, send)
            return

        ctx_token = _current_user_id.set(user.id)
        try:
            manager = StreamableHTTPSessionManager(
                app=mcp._lowlevel_server,
                stateless=True,
                json_response=True,
                # Domen orqali (Vercel/VPS) kirishda Host tekshiruvi to'smasin; auth Bearer orqali
                security_settings=TransportSecuritySettings(enable_dns_rebinding_protection=False),
            )
            async with manager.run():
                await manager.handle_request(scope, receive, send)
        finally:
            _current_user_id.reset(ctx_token)


def main_stdio() -> None:
    """Lokal backend bazasiga to'g'ridan-to'g'ri ulanadigan stdio rejimi (`INTIZOM_TOKEN` bilan)."""
    raw_token = os.environ.get("INTIZOM_TOKEN", "").strip()
    if not raw_token:
        raise SystemExit("INTIZOM_TOKEN muhit o'zgaruvchisi o'rnatilmagan.")
    db = SessionLocal()
    try:
        user = resolve_user_from_token(db, raw_token)
    finally:
        db.close()
    if user is None or not user.is_active:
        raise SystemExit("INTIZOM_TOKEN noto'g'ri yoki foydalanuvchi bloklangan.")
    _current_user_id.set(user.id)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main_stdio()
