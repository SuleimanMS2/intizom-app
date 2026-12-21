"""Qazo namozlar hisobi.

Hisob: balog'atga yetgan oydan muntazam o'qishni boshlagan oygacha bo'lgan har kun uchun
har vaqtdan bitta qazo (Hanafiy mazhabida vitr ham). Ayollar uchun hayz va nifos kunlari
ayiriladi. Oy noma'lum bo'lsa — ehtiyot uchun ko'proq hisoblanadi: balog'at yil boshidan,
muntazam o'qish yil oxiridan.
"""

import datetime as dt

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, func, select

from ..deps import DB, CurrentUser
from ..models import QazaCount, QazaLog, QazaPlan, User
from ..schemas import QazaAdjust, QazaItemOut, QazaOut, QazaPlanIn, QazaPlanOut

router = APIRouter(prefix="/api/qaza", tags=["qaza"])

FARD = ("fajr", "dhuhr", "asr", "maghrib", "isha")
ALL = (*FARD, "witr")
AVG_MONTH_DAYS = 365.2425 / 12


def qaza_days(plan: QazaPlan | QazaPlanIn, today: dt.date) -> int:
    """Qazo qolgan kunlar soni (hayz va nifos kunlari ayirilgan)."""
    if plan.puberty_year is None or plan.regular_year is None:
        return 0
    start = dt.date(plan.puberty_year, plan.puberty_month or 1, 1)
    if plan.regular_month:
        end = dt.date(plan.regular_year, plan.regular_month, 1)
    else:
        end = dt.date(plan.regular_year + 1, 1, 1)
    end = min(end, today)
    days = max(0, (end - start).days)
    excused = round(days / AVG_MONTH_DAYS * plan.haid_days) + plan.nifas_days
    return max(0, days - excused)


def _validate_dates(body: QazaPlanIn, today: dt.date) -> None:
    if body.puberty_year is None or body.regular_year is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Balog'at va muntazam o'qish yilini kiriting")
    if (body.regular_year, body.regular_month or 1) > (today.year, today.month):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Muntazam o'qish sanasi kelajakda bo'lmasligi kerak")
    if (body.regular_year, body.regular_month or 12) < (body.puberty_year, body.puberty_month or 1):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Muntazam o'qish balog'atdan keyin boshlangan bo'lishi kerak"
        )


def _counts(db: DB, user: User) -> dict[str, QazaCount]:
    rows = db.scalars(select(QazaCount).where(QazaCount.user_id == user.id)).all()
    have = {r.prayer: r for r in rows}
    for p in ALL:
        if p not in have:
            have[p] = QazaCount(user_id=user.id, prayer=p, base=0, added=0, done=0)
            db.add(have[p])
    return have


def _state(db: DB, user: User, tz: int) -> QazaOut:
    plan = db.get(QazaPlan, user.id)
    rows = {r.prayer: r for r in db.scalars(select(QazaCount).where(QazaCount.user_id == user.id))}
    prayers = ALL if plan is None or plan.include_witr else FARD
    items = []
    for p in prayers:
        r = rows.get(p)
        total = (r.base + r.added) if r else 0
        done = r.done if r else 0
        items.append(QazaItemOut(prayer=p, total=total, done=done, remaining=max(0, total - done)))

    # Foydalanuvchining mahalliy yarim tuni (tz — JS getTimezoneOffset, daqiqa)
    now = dt.datetime.now(dt.timezone.utc)
    local = now - dt.timedelta(minutes=tz)
    day_start = local.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(minutes=tz)

    def done_since(since: dt.datetime) -> int:
        return int(
            db.scalar(
                select(func.coalesce(func.sum(QazaLog.delta), 0)).where(
                    QazaLog.user_id == user.id,
                    QazaLog.kind == "done",
                    QazaLog.prayer.in_(prayers),
                    QazaLog.created_at >= since,
                )
            )
            or 0
        )

    today_done = done_since(day_start)
    week_done = done_since(day_start - dt.timedelta(days=6))
    return QazaOut(
        plan=QazaPlanOut.model_validate(plan) if plan else None,
        days=qaza_days(plan, local.date()) if plan and plan.mode == "calc" else 0,
        items=items,
        today_done=max(0, today_done),
        week_done=max(0, week_done),
    )


@router.get("", response_model=QazaOut)
def get_qaza(user: CurrentUser, db: DB, tz: int = 0) -> QazaOut:
    return _state(db, user, tz)


@router.put("/plan", response_model=QazaOut)
def save_plan(body: QazaPlanIn, user: CurrentUser, db: DB, tz: int = 0) -> QazaOut:
    """Hisobni saqlash. O'qilgan va qo'shilgan qazolar saqlanib qoladi, faqat asosiy son yangilanadi."""
    today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=tz)).date()
    if body.mode == "calc":
        _validate_dates(body, today)

    plan = db.get(QazaPlan, user.id)
    if plan is None:
        plan = QazaPlan(user_id=user.id)
        db.add(plan)
    for field in ("mode", "puberty_year", "puberty_month", "regular_year", "regular_month",
                  "haid_days", "nifas_days", "include_witr"):
        setattr(plan, field, getattr(body, field))
    plan.updated_at = dt.datetime.now(dt.timezone.utc)

    counts = _counts(db, user)
    if body.mode == "calc":
        days = qaza_days(body, today)
        for p in ALL:
            counts[p].base = days
    else:
        # Qo'lda: kiritilgan son — hozir qolgan qazo
        for p in ALL:
            c = counts[p]
            c.base = body.counts.get(p, 0) + c.done
            c.added = 0
    db.commit()
    return _state(db, user, tz)


@router.post("/{prayer}/adjust", response_model=QazaOut)
def adjust(prayer: str, body: QazaAdjust, user: CurrentUser, db: DB, tz: int = 0) -> QazaOut:
    if prayer not in ALL:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bunday namoz yo'q")
    if db.get(QazaPlan, user.id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Avval qazo hisobini kiriting")
    if body.delta == 0:
        return _state(db, user, tz)
    c = _counts(db, user)[prayer]
    if body.kind == "done":
        new_done = c.done + body.delta
        if new_done > c.base + c.added:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu namozdan qazo qolmagan")
        if new_done < 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Qiymat noto'g'ri")
        c.done = new_done
    else:
        new_added = c.added + body.delta
        if new_added < 0 or c.base + new_added < c.done:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Qiymat noto'g'ri")
        c.added = new_added
    db.add(QazaLog(user_id=user.id, prayer=prayer, kind=body.kind, delta=body.delta))
    db.commit()
    return _state(db, user, tz)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def reset(user: CurrentUser, db: DB) -> None:
    """Qazo hisobini butunlay tozalash."""
    db.execute(delete(QazaLog).where(QazaLog.user_id == user.id))
    db.execute(delete(QazaCount).where(QazaCount.user_id == user.id))
    db.execute(delete(QazaPlan).where(QazaPlan.user_id == user.id))
    db.commit()
