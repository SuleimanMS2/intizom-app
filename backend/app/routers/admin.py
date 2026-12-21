"""Admin panel API — faqat is_admin=True foydalanuvchilar uchun."""

import datetime as dt
from collections import Counter, defaultdict
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select

from ..deps import DB, AdminUser
from ..models import (
    Feedback,
    FinanceEntry,
    FocusSession,
    Habit,
    HabitLog,
    Note,
    PrayerLog,
    QazaLog,
    Task,
    User,
)
from ..schemas import (
    AdminAnalytics,
    AdminCount,
    AdminDayPoint,
    AdminRange,
    AdminStats,
    AdminUsage,
    AdminUserOut,
    AdminUsersPage,
    AdminUserUpdate,
    AppConfig,
    FeedbackKind,
    FeedbackOut,
    FeedbackStatus,
    FeedbackUpdate,
)
from ..settings_store import load_config, save_config

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _count(db: DB, stmt) -> int:
    return db.scalar(stmt) or 0


@router.get("/stats", response_model=AdminStats)
def stats(_: AdminUser, db: DB) -> AdminStats:
    now = _now()
    day = now - dt.timedelta(days=1)
    week = now - dt.timedelta(days=7)
    return AdminStats(
        users_total=_count(db, select(func.count(User.id))),
        users_new_7d=_count(db, select(func.count(User.id)).where(User.created_at >= week)),
        active_today=_count(db, select(func.count(User.id)).where(User.last_seen_at >= day)),
        active_7d=_count(db, select(func.count(User.id)).where(User.last_seen_at >= week)),
        blocked=_count(db, select(func.count(User.id)).where(User.is_active.is_(False))),
        feedback_new=_count(db, select(func.count(Feedback.id)).where(Feedback.status == "new")),
        feedback_total=_count(db, select(func.count(Feedback.id))),
        habits_total=_count(db, select(func.count(Habit.id))),
        tasks_total=_count(db, select(func.count(Task.id))),
        notes_total=_count(db, select(func.count(Note.id))),
    )


# ---------- Statistika (davr bo'yicha) ----------

# Kunlar Toshkent vaqti bilan hisoblanadi (O'zbekistonda yozgi vaqt yo'q)
TZ = dt.timezone(dt.timedelta(hours=5), "Asia/Tashkent")
# last_seen_at 5 daqiqada bir yoziladi, shuning uchun "hozir ilovada" — oxirgi 10 daqiqa
ONLINE_WINDOW = dt.timedelta(minutes=10)
# Foydalanuvchi amallari: bo'lim -> (foydalanuvchi, vaqt) so'rovi
FEATURES = ("habits", "tasks", "focus", "finance", "notes", "prayer", "qaza")


def _utc(v: dt.datetime) -> dt.datetime:
    # SQLite vaqt mintaqasini saqlamaydi: bunday qiymatlar UTC deb olinadi
    return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)


def _activity(db: DB, since: dt.datetime) -> dict[str, list[tuple[int, dt.datetime]]]:
    """Davr ichidagi har bir amal: kim va qachon. Kunlarga bo'lish Python'da —
    shunda SQLite va PostgreSQL'da bir xil ishlaydi."""
    queries = {
        "habits": select(Habit.user_id, HabitLog.created_at).join(Habit, Habit.id == HabitLog.habit_id).where(HabitLog.created_at >= since),
        "tasks": select(Task.user_id, Task.created_at).where(Task.created_at >= since),
        "focus": select(FocusSession.user_id, FocusSession.created_at).where(FocusSession.created_at >= since),
        "finance": select(FinanceEntry.user_id, FinanceEntry.created_at).where(FinanceEntry.created_at >= since),
        "notes": select(Note.user_id, Note.created_at).where(Note.created_at >= since),
        "prayer": select(PrayerLog.user_id, PrayerLog.created_at).where(PrayerLog.created_at >= since),
        "qaza": select(QazaLog.user_id, QazaLog.created_at).where(QazaLog.created_at >= since, QazaLog.delta > 0),
    }
    return {key: [(uid, _utc(at)) for uid, at in db.execute(q).all()] for key, q in queries.items()}


@router.get("/analytics", response_model=AdminAnalytics)
def analytics(_: AdminUser, db: DB, range_: Annotated[AdminRange, Query(alias="range")] = 30) -> AdminAnalytics:
    now = _now()
    today = now.astimezone(TZ).date()
    first = today - dt.timedelta(days=range_ - 1)
    since = dt.datetime.combine(first, dt.time(), TZ).astimezone(dt.timezone.utc)
    today_start = dt.datetime.combine(today, dt.time(), TZ).astimezone(dt.timezone.utc)
    local_day = lambda at: _utc(at).astimezone(TZ).date()  # noqa: E731

    activity = _activity(db, since)
    day_users: dict[dt.date, set[int]] = defaultdict(set)
    day_actions: Counter[dt.date] = Counter()
    user_actions: Counter[int] = Counter()
    feature_users: dict[str, set[int]] = {key: set() for key in FEATURES}
    for key, rows in activity.items():
        for uid, at in rows:
            day = local_day(at)
            day_users[day].add(uid)
            day_actions[day] += 1
            user_actions[uid] += 1
            feature_users[key].add(uid)

    signups = Counter(local_day(at) for at in db.scalars(select(User.created_at).where(User.created_at >= since)))
    days = [first + dt.timedelta(days=i) for i in range(range_)]

    def seen_since(delta: dt.timedelta | None = None, start: dt.datetime | None = None) -> int:
        return _count(db, select(func.count(User.id)).where(User.last_seen_at >= (start or now - delta)))

    top = user_actions.most_common(8)
    names = dict(db.execute(select(User.id, User.name).where(User.id.in_([uid for uid, _ in top] or [0]))).all())
    regions = db.execute(
        select(User.region, func.count(User.id).label("n"))
        .where(User.prayer_mode.is_(True))
        .group_by(User.region)
        .order_by(func.count(User.id).desc(), User.region)
        .limit(8)
    ).all()
    recent = db.scalars(select(User).order_by(User.created_at.desc(), User.id.desc()).limit(10)).all()

    usage = AdminUsage(
        habits_active=_count(db, select(func.count(Habit.id)).where(Habit.archived.is_(False))),
        habit_checkins=len(activity["habits"]),
        tasks_created=len(activity["tasks"]),
        tasks_done=_count(db, select(func.count(Task.id)).where(Task.created_at >= since, Task.done.is_(True))),
        focus_sessions=len(activity["focus"]),
        focus_minutes=_count(db, select(func.sum(FocusSession.minutes)).where(FocusSession.created_at >= since)),
        finance_entries=len(activity["finance"]),
        notes_total=_count(db, select(func.count(Note.id))),
        notes_created=len(activity["notes"]),
        prayers_marked=len(activity["prayer"]),
        prayer_mode_users=_count(db, select(func.count(User.id)).where(User.prayer_mode.is_(True))),
        # O'qilgan qazolar (bekor qilinganlari ayirilgan holda)
        qaza_done=max(0, _count(db, select(func.sum(QazaLog.delta)).where(QazaLog.kind == "done", QazaLog.created_at >= since))),
        feedback_total=_count(db, select(func.count(Feedback.id))),
        feedback_new=_count(db, select(func.count(Feedback.id)).where(Feedback.status == "new")),
        feedback_period=_count(db, select(func.count(Feedback.id)).where(Feedback.created_at >= since)),
    )

    return AdminAnalytics(
        range=range_,
        today=today,
        online=seen_since(ONLINE_WINDOW),
        today_seen=seen_since(start=today_start),
        today_signups=signups[today],
        today_actions=day_actions[today],
        users_total=_count(db, select(func.count(User.id))),
        users_new=sum(signups.values()),
        users_active=len(set().union(*day_users.values())) if day_users else 0,
        wau=seen_since(dt.timedelta(days=7)),
        mau=seen_since(dt.timedelta(days=30)),
        blocked=_count(db, select(func.count(User.id)).where(User.is_active.is_(False))),
        actions=sum(day_actions.values()),
        days=[AdminDayPoint(day=d, active=len(day_users[d]), actions=day_actions[d], signups=signups[d]) for d in days],
        features=sorted(
            (AdminCount(key=k, value=len(v)) for k, v in feature_users.items()),
            key=lambda c: (-c.value, FEATURES.index(c.key)),
        ),
        top_users=[AdminCount(key=str(uid), label=names.get(uid, ""), value=n) for uid, n in top],
        regions=[AdminCount(key=r, value=n) for r, n in regions],
        usage=usage,
        recent_users=_users_out(db, recent),
    )


# ---------- Foydalanuvchilar ----------


@router.get("/users", response_model=AdminUsersPage)
def users(
    _: AdminUser,
    db: DB,
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> AdminUsersPage:
    base = select(User)
    if q.strip():
        term = q.strip()
        base = base.where(or_(User.email.icontains(term, autoescape=True), User.name.icontains(term, autoescape=True)))
    total = _count(db, select(func.count()).select_from(base.subquery()))
    rows = db.scalars(base.order_by(User.created_at.desc(), User.id.desc()).offset((page - 1) * size).limit(size)).all()

    return AdminUsersPage(total=total, items=_users_out(db, rows))


def _users_out(db: DB, rows) -> list[AdminUserOut]:
    """Foydalanuvchilar ro'yxati — har biridagi odat, vazifa va qaydlar soni bilan."""
    ids = [u.id for u in rows] or [0]

    def counts(model) -> dict[int, int]:
        return dict(db.execute(select(model.user_id, func.count(model.id)).where(model.user_id.in_(ids)).group_by(model.user_id)).all())

    habits, tasks, notes = counts(Habit), counts(Task), counts(Note)
    return [
        AdminUserOut(
            id=u.id,
            email=u.email,
            name=u.name,
            is_admin=u.is_admin,
            is_active=u.is_active,
            prayer_mode=u.prayer_mode,
            region=u.region,
            created_at=u.created_at,
            last_seen_at=u.last_seen_at,
            habits=habits.get(u.id, 0),
            tasks=tasks.get(u.id, 0),
            notes=notes.get(u.id, 0),
        )
        for u in rows
    ]


def _target(db: DB, admin: User, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Foydalanuvchi topilmadi")
    if user.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "O'z hisobingizni bu yerdan o'zgartirib bo'lmaydi")
    if user.is_admin:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Boshqa administratorni bu yerdan o'zgartirib bo'lmaydi")
    return user


@router.patch("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_user(user_id: int, body: AdminUserUpdate, admin: AdminUser, db: DB) -> Response:
    user = _target(db, admin, user_id)
    if body.is_active is not None:
        user.is_active = body.is_active
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, admin: AdminUser, db: DB) -> Response:
    """Hisob va uning barcha ma'lumotlari o'chadi (takliflari saqlanib qoladi)."""
    user = _target(db, admin, user_id)
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Takliflar ----------


def _feedback_out(f: Feedback, u: User | None) -> FeedbackOut:
    return FeedbackOut(
        id=f.id,
        kind=f.kind,
        message=f.message,
        rating=f.rating,
        platform=f.platform,
        app_version=f.app_version,
        locale=f.locale,
        status=f.status,
        admin_note=f.admin_note,
        user_id=f.user_id,
        user_name=u.name if u else None,
        user_email=u.email if u else None,
        created_at=f.created_at,
        updated_at=f.updated_at,
    )


@router.get("/feedback", response_model=list[FeedbackOut])
def list_feedback(
    _: AdminUser,
    db: DB,
    status_: FeedbackStatus | None = Query(default=None, alias="status"),
    kind: FeedbackKind | None = None,
) -> list[FeedbackOut]:
    stmt = select(Feedback, User).outerjoin(User, User.id == Feedback.user_id)
    if status_:
        stmt = stmt.where(Feedback.status == status_)
    if kind:
        stmt = stmt.where(Feedback.kind == kind)
    stmt = stmt.order_by(Feedback.created_at.desc(), Feedback.id.desc()).limit(500)
    return [_feedback_out(f, u) for f, u in db.execute(stmt).all()]


def _get_feedback(db: DB, feedback_id: int) -> Feedback:
    f = db.get(Feedback, feedback_id)
    if f is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Xabar topilmadi")
    return f


@router.patch("/feedback/{feedback_id}", response_model=FeedbackOut)
def update_feedback(feedback_id: int, body: FeedbackUpdate, _: AdminUser, db: DB) -> FeedbackOut:
    f = _get_feedback(db, feedback_id)
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(f, field, value)
    f.updated_at = _now()
    db.commit()
    db.refresh(f)
    return _feedback_out(f, db.get(User, f.user_id) if f.user_id else None)


@router.delete("/feedback/{feedback_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feedback(feedback_id: int, _: AdminUser, db: DB) -> Response:
    db.delete(_get_feedback(db, feedback_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Sozlamalar (bo'limlar, e'lon) ----------


@router.get("/settings", response_model=AppConfig)
def get_settings(_: AdminUser, db: DB) -> AppConfig:
    return load_config(db)


@router.put("/settings", response_model=AppConfig)
def put_settings(body: AppConfig, _: AdminUser, db: DB) -> AppConfig:
    return save_config(db, body)
