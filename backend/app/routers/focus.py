"""Fokus taymeri (pomodoro): tugallangan sessiyalar va statistika."""

import datetime as dt

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from ..deps import DB, CurrentUser
from ..models import FocusSession, Habit, Task
from ..schemas import FocusDay, FocusIn, FocusSessionOut, FocusStats, FocusTotal

router = APIRouter(prefix="/api/focus", tags=["focus"])

RECENT = 10


def _out(s: FocusSession) -> FocusSessionOut:
    return FocusSessionOut(
        id=s.id,
        date=s.date,
        started_at=s.started_at,
        minutes=s.minutes,
        label=s.label,
        habit_id=s.habit_id,
        task_id=s.task_id,
    )


@router.post("/sessions", response_model=FocusSessionOut, status_code=status.HTTP_201_CREATED)
def add_session(body: FocusIn, user: CurrentUser, db: DB) -> FocusSessionOut:
    label = ""
    if body.habit_id is not None:
        habit = db.get(Habit, body.habit_id)
        if habit is None or habit.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Odat topilmadi")
        label = habit.name
    if body.task_id is not None:
        task = db.get(Task, body.task_id)
        if task is None or task.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Vazifa topilmadi")
        label = label or task.title
    s = FocusSession(
        user_id=user.id,
        date=body.date,
        started_at=body.started_at,
        minutes=body.minutes,
        habit_id=body.habit_id,
        task_id=body.task_id,
        label=label[:200],
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return _out(s)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, user: CurrentUser, db: DB) -> Response:
    s = db.get(FocusSession, session_id)
    if s is None or s.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Fokus sessiyasi topilmadi")
    db.delete(s)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/stats", response_model=FocusStats)
def get_stats(user: CurrentUser, db: DB, today: dt.date | None = None) -> FocusStats:
    today_ = today or dt.date.today()
    week_start = today_ - dt.timedelta(days=today_.weekday())
    month_start = today_.replace(day=1)
    first = min(week_start, month_start)

    rows = db.execute(
        select(FocusSession.date, func.count(), func.sum(FocusSession.minutes))
        .where(FocusSession.user_id == user.id, FocusSession.date >= first, FocusSession.date <= today_)
        .group_by(FocusSession.date)
    ).all()
    by_day = {d: FocusTotal(count=c, minutes=m or 0) for d, c, m in rows}

    def total(start: dt.date) -> FocusTotal:
        items = [v for d, v in by_day.items() if d >= start]
        return FocusTotal(count=sum(i.count for i in items), minutes=sum(i.minutes for i in items))

    month = total(month_start)
    week_days = []
    for i in range(7):
        d = week_start + dt.timedelta(days=i)
        v = by_day.get(d, FocusTotal())
        week_days.append(FocusDay(date=d, count=v.count, minutes=v.minutes))

    recent = db.scalars(
        select(FocusSession)
        .where(FocusSession.user_id == user.id)
        .order_by(FocusSession.started_at.desc(), FocusSession.id.desc())
        .limit(RECENT)
    ).all()

    return FocusStats(
        today=by_day.get(today_, FocusTotal()),
        week=total(week_start),
        month=month,
        avg_daily=round(month.count / today_.day, 1),
        week_days=week_days,
        recent=[_out(s) for s in recent],
    )
