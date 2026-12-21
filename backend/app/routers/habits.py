import datetime as dt
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..deps import DB, CurrentUser
from ..habit_stats import compute_stats
from ..models import Habit, HabitBlockOverride, HabitLog, User
from ..schemas import (
    HabitBlockIn,
    HabitBlockOut,
    HabitIn,
    HabitLogsOut,
    HabitOut,
    HabitUpdate,
)

router = APIRouter(prefix="/api/habits", tags=["habits"])


def load_done(db: Session, habit_ids: list[int]) -> dict[int, set[dt.date]]:
    result: dict[int, set[dt.date]] = defaultdict(set)
    if habit_ids:
        rows = db.execute(
            select(HabitLog.habit_id, HabitLog.date).where(HabitLog.habit_id.in_(habit_ids))
        )
        for habit_id, day in rows:
            result[habit_id].add(day)
    return result


def load_overrides(
    db: Session, habit_ids: list[int], day: dt.date
) -> dict[int, HabitBlockOverride]:
    if not habit_ids:
        return {}
    rows = db.scalars(
        select(HabitBlockOverride).where(
            HabitBlockOverride.habit_id.in_(habit_ids), HabitBlockOverride.date == day
        )
    )
    return {o.habit_id: o for o in rows}


def is_scheduled(habit: Habit, day: dt.date) -> bool:
    return day.weekday() in habit.weekdays and day >= habit.start_date


def to_out(
    habit: Habit,
    done: set[dt.date],
    on: dt.date,
    today: dt.date,
    override: HabitBlockOverride | None = None,
) -> HabitOut:
    weekdays = habit.weekdays
    s = compute_stats(set(weekdays), habit.start_date, done, today)
    recent_from = today - dt.timedelta(days=27)
    scheduled = is_scheduled(habit, on)
    day_start, day_minutes, moved = None, None, False
    if scheduled and override is not None:
        day_start, day_minutes, moved = override.block_start, override.block_minutes, True
    elif scheduled:
        day_start, day_minutes = habit.block_start, habit.block_minutes
    return HabitOut(
        id=habit.id,
        name=habit.name,
        icon=habit.icon,
        color=habit.color,  # type: ignore[arg-type]
        time_of_day=habit.time_of_day,  # type: ignore[arg-type]
        days=weekdays,
        cue=habit.cue,
        two_minute=habit.two_minute,
        archived=habit.archived,
        sort_order=habit.sort_order,
        start_date=habit.start_date,
        scheduled=scheduled,
        done=on in done,
        current_streak=s.current_streak,
        best_streak=s.best_streak,
        total_done=s.total_done,
        rate_30=s.rate_30,
        recent=sorted(d for d in done if recent_from <= d <= today),
        block_start=habit.block_start,
        block_minutes=habit.block_minutes,
        day_block_start=day_start,
        day_block_minutes=day_minutes,
        day_block_moved=moved,
    )


def get_habit(db: Session, user: User, habit_id: int) -> Habit:
    habit = db.get(Habit, habit_id)
    if habit is None or habit.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Odat topilmadi")
    return habit


def _single_out(db: Session, habit: Habit, on: dt.date, today: dt.date) -> HabitOut:
    override = load_overrides(db, [habit.id], on).get(habit.id)
    return to_out(habit, load_done(db, [habit.id])[habit.id], on, today, override)


@router.get("", response_model=list[HabitOut])
def list_habits(
    user: CurrentUser,
    db: DB,
    date: dt.date | None = None,
    today: dt.date | None = None,
    include_archived: bool = False,
) -> list[HabitOut]:
    """`date` — ko'rilayotgan kun, `today` — foydalanuvchining bugungi sanasi."""
    today_ = today or dt.date.today()
    on = date or today_
    q = select(Habit).where(Habit.user_id == user.id)
    if not include_archived:
        q = q.where(Habit.archived.is_(False))
    habits = db.scalars(q.order_by(Habit.sort_order, Habit.id)).all()
    ids = [h.id for h in habits]
    done = load_done(db, ids)
    overrides = load_overrides(db, ids, on)
    return [to_out(h, done.get(h.id, set()), on, today_, overrides.get(h.id)) for h in habits]


@router.post("", response_model=HabitOut, status_code=status.HTTP_201_CREATED)
def create_habit(body: HabitIn, user: CurrentUser, db: DB) -> HabitOut:
    start = body.start_date or dt.date.today()
    max_order = db.scalar(select(func.max(Habit.sort_order)).where(Habit.user_id == user.id))
    habit = Habit(
        user_id=user.id,
        name=body.name,
        icon=body.icon,
        color=body.color,
        time_of_day=body.time_of_day,
        days="".join(str(d) for d in body.days),
        cue=body.cue.strip(),
        two_minute=body.two_minute.strip(),
        start_date=start,
        sort_order=(max_order or 0) + 1,
        block_start=body.block_start,
        block_minutes=body.block_minutes,
    )
    db.add(habit)
    db.commit()
    db.refresh(habit)
    return to_out(habit, set(), start, start)


@router.patch("/{habit_id}", response_model=HabitOut)
def update_habit(
    habit_id: int,
    body: HabitUpdate,
    user: CurrentUser,
    db: DB,
    date: dt.date | None = None,
    today: dt.date | None = None,
) -> HabitOut:
    habit = get_habit(db, user, habit_id)
    data = body.model_dump(exclude_unset=True)
    block = {k: data.pop(k) for k in ("block_start", "block_minutes") if k in data}
    if any(v is None for v in block.values()):
        # Vaqt bloki olib tashlanadi: odatiy blok ham, kunlik siljitishlar ham
        habit.block_start = None
        habit.block_minutes = None
        habit.block_overrides.clear()
    else:
        for field, value in block.items():
            setattr(habit, field, value)
    if (habit.block_start is None) != (habit.block_minutes is None):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Vaqt bloki uchun boshlanish va davomiylik birga beriladi",
        )
    for field, value in data.items():
        if value is None:
            continue
        if field == "days":
            value = "".join(str(d) for d in value)
        elif isinstance(value, str):
            value = value.strip()
        setattr(habit, field, value)
    db.commit()
    db.refresh(habit)
    today_ = today or dt.date.today()
    return _single_out(db, habit, date or today_, today_)


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_habit(habit_id: int, user: CurrentUser, db: DB) -> Response:
    habit = get_habit(db, user, habit_id)
    db.delete(habit)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/logs", response_model=list[HabitLogsOut])
def range_logs(start: dt.date, end: dt.date, user: CurrentUser, db: DB) -> list[HabitLogsOut]:
    """Barcha odatlarning [start, end] oralig'idagi bajarilgan kunlari (oylik ro'yxat uchun)."""
    if end < start or (end - start).days > 62:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sana oralig'i noto'g'ri (ko'pi 62 kun)")
    rows = db.execute(
        select(HabitLog.habit_id, HabitLog.date)
        .join(Habit, Habit.id == HabitLog.habit_id)
        .where(Habit.user_id == user.id, HabitLog.date >= start, HabitLog.date <= end)
        .order_by(HabitLog.date)
    )
    by_habit: dict[int, list[dt.date]] = defaultdict(list)
    for habit_id, day in rows:
        by_habit[habit_id].append(day)
    return [HabitLogsOut(habit_id=h, dates=d) for h, d in by_habit.items()]


@router.get("/blocks", response_model=list[HabitBlockOut])
def range_blocks(
    start: dt.date, end: dt.date, user: CurrentUser, db: DB
) -> list[HabitBlockOut]:
    """[start, end] oralig'ida alohida kunga siljitilgan vaqt bloklari (hafta jadvali uchun)."""
    if end < start or (end - start).days > 62:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sana oralig'i noto'g'ri (ko'pi 62 kun)")
    rows = db.execute(
        select(HabitBlockOverride, Habit)
        .join(Habit, Habit.id == HabitBlockOverride.habit_id)
        .where(
            Habit.user_id == user.id,
            HabitBlockOverride.date >= start,
            HabitBlockOverride.date <= end,
        )
        .order_by(HabitBlockOverride.date, HabitBlockOverride.habit_id)
    )
    return [
        HabitBlockOut(
            habit_id=o.habit_id, date=o.date, block_start=o.block_start, block_minutes=o.block_minutes
        )
        for o, habit in rows
        if is_scheduled(habit, o.date)
    ]


@router.put("/{habit_id}/blocks/{day}", response_model=HabitOut)
def move_block(
    habit_id: int,
    day: dt.date,
    body: HabitBlockIn,
    user: CurrentUser,
    db: DB,
    today: dt.date | None = None,
) -> HabitOut:
    """Faqat `day` kunidagi vaqt blokini siljitish (takroriy chaqiruv xavfsiz)."""
    habit = get_habit(db, user, habit_id)
    if not is_scheduled(habit, day):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu kun odat jadvalida yo'q")
    override = db.scalar(
        select(HabitBlockOverride).where(
            HabitBlockOverride.habit_id == habit.id, HabitBlockOverride.date == day
        )
    )
    same_as_default = (body.block_start, body.block_minutes) == (
        habit.block_start,
        habit.block_minutes,
    )
    if same_as_default:
        if override is not None:
            db.delete(override)
    elif override is None:
        db.add(
            HabitBlockOverride(
                habit_id=habit.id,
                date=day,
                block_start=body.block_start,
                block_minutes=body.block_minutes,
            )
        )
    else:
        override.block_start = body.block_start
        override.block_minutes = body.block_minutes
    try:
        db.commit()
    except IntegrityError:  # parallel so'rov shu kunni allaqachon yozgan
        db.rollback()
        override = db.scalar(
            select(HabitBlockOverride).where(
                HabitBlockOverride.habit_id == habit.id, HabitBlockOverride.date == day
            )
        )
        if override is not None:
            override.block_start = body.block_start
            override.block_minutes = body.block_minutes
            db.commit()
    return _single_out(db, habit, day, today or dt.date.today())


@router.delete("/{habit_id}/blocks/{day}", response_model=HabitOut)
def reset_block(
    habit_id: int, day: dt.date, user: CurrentUser, db: DB, today: dt.date | None = None
) -> HabitOut:
    """`day` kunini odatiy vaqt blokiga qaytarish."""
    habit = get_habit(db, user, habit_id)
    override = db.scalar(
        select(HabitBlockOverride).where(
            HabitBlockOverride.habit_id == habit.id, HabitBlockOverride.date == day
        )
    )
    if override is not None:
        db.delete(override)
        db.commit()
    return _single_out(db, habit, day, today or dt.date.today())


@router.put("/{habit_id}/logs/{day}", response_model=HabitOut)
def mark_done(
    habit_id: int, day: dt.date, user: CurrentUser, db: DB, today: dt.date | None = None
) -> HabitOut:
    """Odatni `day` kuni bajarilgan deb belgilash (takroriy chaqiruv xavfsiz)."""
    today_ = today or dt.date.today()
    # Foydalanuvchi vaqt mintaqasi serverdan oldinda bo'lishi mumkin — 1 kun ruxsat
    if day > max(today_, dt.date.today() + dt.timedelta(days=1)):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Kelajakdagi kun uchun belgilab bo'lmaydi"
        )
    habit = get_habit(db, user, habit_id)
    exists = db.scalar(
        select(HabitLog.id).where(HabitLog.habit_id == habit.id, HabitLog.date == day)
    )
    if exists is None:
        db.add(HabitLog(habit_id=habit.id, date=day))
        try:
            db.commit()
        except IntegrityError:  # parallel so'rov allaqachon yozgan
            db.rollback()
    return _single_out(db, habit, day, today_)


@router.delete("/{habit_id}/logs/{day}", response_model=HabitOut)
def unmark_done(
    habit_id: int, day: dt.date, user: CurrentUser, db: DB, today: dt.date | None = None
) -> HabitOut:
    habit = get_habit(db, user, habit_id)
    log = db.scalar(
        select(HabitLog).where(HabitLog.habit_id == habit.id, HabitLog.date == day)
    )
    if log is not None:
        db.delete(log)
        db.commit()
    return _single_out(db, habit, day, today or dt.date.today())
