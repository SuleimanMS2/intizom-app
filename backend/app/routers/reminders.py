"""Telefonda lokal bildirishnomalarni rejalashtirish uchun ma'lumot.

Bir so'rovda keyingi kunlarning namoz vaqtlari (namoz rejimi yoqilgan bo'lsa),
shu kunlarga rejalashtirilgan va hali bajarilmagan odatlar hamda
bajarilmagan vazifalar qaytariladi.
"""

import datetime as dt

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from ..deps import DB, CurrentUser
from ..models import Habit, HabitLog, Task
from ..prayer import DEFAULT_REGION, REGIONS, jamoat_times, prayer_times
from ..settings_store import load_config

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


class ReminderHabit(BaseModel):
    id: int
    name: str
    icon: str
    time_of_day: str


class ReminderTask(BaseModel):
    id: int
    title: str
    time: str | None
    slot: str | None


class ReminderPrayer(BaseModel):
    times: dict[str, str]
    jamoat: dict[str, str] | None


class ReminderDay(BaseModel):
    date: dt.date
    is_friday: bool
    prayer: ReminderPrayer | None
    habits: list[ReminderHabit]
    tasks: list[ReminderTask]


@router.get("", response_model=list[ReminderDay])
def reminders(
    user: CurrentUser,
    db: DB,
    start: dt.date | None = None,
    days: int = Query(default=7, ge=1, le=14),
) -> list[ReminderDay]:
    cfg = load_config(db)
    # Eslatmalar o'chiq bo'lsa — bo'sh ro'yxat: eski ilova versiyalari ham rejalashtirilganlarini bekor qiladi
    if not cfg.features.notifications:
        return []
    first = start or dt.date.today()
    last = first + dt.timedelta(days=days - 1)
    region = user.region if user.region in REGIONS else DEFAULT_REGION
    # Admin "Namoz" bo'limini o'chirgan bo'lsa — namoz eslatmalari ham yo'q
    prayer_on = user.prayer_mode and cfg.features.prayer

    habits = db.scalars(
        select(Habit).where(Habit.user_id == user.id, Habit.archived.is_(False)).order_by(Habit.sort_order, Habit.id)
    ).all()
    done = {
        (hid, d)
        for hid, d in db.execute(
            select(HabitLog.habit_id, HabitLog.date).where(
                HabitLog.habit_id.in_([h.id for h in habits] or [0]),
                HabitLog.date >= first,
                HabitLog.date <= last,
            )
        )
    }
    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.done.is_(False), Task.date >= first, Task.date <= last)
        .order_by(Task.date, Task.sort_order, Task.id)
    ).all()

    out: list[ReminderDay] = []
    for i in range(days):
        day = first + dt.timedelta(days=i)
        out.append(
            ReminderDay(
                date=day,
                is_friday=day.weekday() == 4,
                prayer=ReminderPrayer(times=prayer_times(day, region), jamoat=jamoat_times(day, region))
                if prayer_on
                else None,
                habits=[
                    ReminderHabit(id=h.id, name=h.name, icon=h.icon, time_of_day=h.time_of_day)
                    for h in habits
                    if day >= h.start_date and day.weekday() in h.weekdays and (h.id, day) not in done
                ],
                tasks=[
                    ReminderTask(id=t.id, title=t.title, time=t.time, slot=t.slot) for t in tasks if t.date == day
                ],
            )
        )
    return out
