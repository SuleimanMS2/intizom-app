import datetime as dt

from fastapi import APIRouter, Query
from sqlalchemy import case, func, select

from ..deps import DB, CurrentUser
from ..habit_stats import compute_stats
from ..models import Habit, PrayerLog, Task
from ..schemas import HabitStatOut, HeatDay, StatsOut
from .habits import load_done

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(
    user: CurrentUser,
    db: DB,
    today: dt.date | None = None,
    days: int = Query(default=112, ge=7, le=371),
) -> StatsOut:
    today_ = today or dt.date.today()
    habits = db.scalars(
        select(Habit)
        .where(Habit.user_id == user.id, Habit.archived.is_(False))
        .order_by(Habit.sort_order, Habit.id)
    ).all()
    done = load_done(db, [h.id for h in habits])
    plans = [(h, set(h.weekdays), done.get(h.id, set())) for h in habits]

    per_habit: list[HabitStatOut] = []
    for h, weekdays, d in plans:
        s = compute_stats(weekdays, h.start_date, d, today_)
        per_habit.append(
            HabitStatOut(
                id=h.id,
                name=h.name,
                icon=h.icon,
                color=h.color,  # type: ignore[arg-type]
                current_streak=s.current_streak,
                best_streak=s.best_streak,
                total_done=s.total_done,
                rate_30=s.rate_30,
            )
        )

    def day_counts(day: dt.date) -> tuple[int, int]:
        scheduled = done_n = 0
        for h, weekdays, d in plans:
            if day in d:
                done_n += 1
            if day >= h.start_date and day.weekday() in weekdays:
                scheduled += 1
        return scheduled, done_n

    heatmap: list[HeatDay] = []
    for i in range(days - 1, -1, -1):
        day = today_ - dt.timedelta(days=i)
        sched, dn = day_counts(day)
        heatmap.append(HeatDay(date=day, scheduled=sched, done=dn))

    # Hafta kunlari bo'yicha bajarilish foizi (oxirgi 8 hafta)
    planned = [0] * 7
    hit = [0] * 7
    for i in range(56):
        day = today_ - dt.timedelta(days=i)
        wd = day.weekday()
        for h, weekdays, d in plans:
            if day < h.start_date or wd not in weekdays:
                continue
            if day in d:
                planned[wd] += 1
                hit[wd] += 1
            elif day != today_:
                planned[wd] += 1
    weekday_rates = [round(hit[i] / planned[i], 3) if planned[i] else 0.0 for i in range(7)]

    started = [s for s, h in zip(per_habit, habits) if h.start_date <= today_]
    avg_rate = round(sum(s.rate_30 for s in started) / len(started), 3) if started else 0.0

    month_ago = today_ - dt.timedelta(days=29)
    tasks_total, tasks_done = db.execute(
        select(func.count(Task.id), func.sum(case((Task.done.is_(True), 1), else_=0))).where(
            Task.user_id == user.id, Task.date >= month_ago, Task.date <= today_
        )
    ).one()

    prayers_done_7 = db.scalar(
        select(func.count(PrayerLog.id)).where(
            PrayerLog.user_id == user.id,
            PrayerLog.date > today_ - dt.timedelta(days=7),
            PrayerLog.date <= today_,
        )
    )

    today_sched, today_done = day_counts(today_)
    return StatsOut(
        today=today_,
        habits_active=len(habits),
        today_scheduled=today_sched,
        today_done=today_done,
        best_streak=max((s.best_streak for s in per_habit), default=0),
        total_done=sum(s.total_done for s in per_habit),
        avg_rate_30=avg_rate,
        tasks_done_30=tasks_done or 0,
        tasks_total_30=tasks_total or 0,
        prayers_done_7=prayers_done_7 or 0,
        heatmap=heatmap,
        weekdays=weekday_rates,
        habits=per_habit,
    )
