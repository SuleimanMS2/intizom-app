import datetime as dt

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import case, func, select

from ..deps import DB, CurrentUser
from ..models import Task
from ..schemas import DaySummary, TaskIn, TaskOut, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _get_task(db: DB, user_id: int, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vazifa topilmadi")
    return task


@router.get("", response_model=list[TaskOut])
def list_tasks(user: CurrentUser, db: DB, date: dt.date = Query(...)) -> list[Task]:
    q = (
        select(Task)
        .where(Task.user_id == user.id, Task.date == date)
        .order_by(Task.sort_order, Task.id)
    )
    return list(db.scalars(q).all())


@router.get("/summary", response_model=list[DaySummary])
def tasks_summary(
    user: CurrentUser, db: DB, start: dt.date = Query(...), end: dt.date = Query(...)
) -> list[DaySummary]:
    """Kunlar bo'yicha vazifalar soni (hafta tasmasidagi nuqtalar uchun)."""
    if end < start or (end - start).days > 62:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sana oralig'i noto'g'ri (ko'pi 62 kun)")
    rows = db.execute(
        select(
            Task.date,
            func.count(Task.id),
            func.sum(case((Task.done.is_(True), 1), else_=0)),
        )
        .where(Task.user_id == user.id, Task.date >= start, Task.date <= end)
        .group_by(Task.date)
        .order_by(Task.date)
    )
    return [DaySummary(date=d, total=total, done=done or 0) for d, total, done in rows]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskIn, user: CurrentUser, db: DB) -> Task:
    max_order = db.scalar(
        select(func.max(Task.sort_order)).where(Task.user_id == user.id, Task.date == body.date)
    )
    task = Task(
        user_id=user.id,
        title=body.title,
        date=body.date,
        time=body.time,
        slot=body.slot,
        important=body.important,
        sort_order=(max_order or 0) + 1,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskUpdate, user: CurrentUser, db: DB) -> Task:
    task = _get_task(db, user.id, task_id)
    data = body.model_dump(exclude_unset=True)
    for field, value in data.items():
        # time/slot uchun null — olib tashlash; boshqa maydonlarda null e'tiborsiz
        if value is None and field not in ("time", "slot"):
            continue
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, user: CurrentUser, db: DB) -> Response:
    task = _get_task(db, user.id, task_id)
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
