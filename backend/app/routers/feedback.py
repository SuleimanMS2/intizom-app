import datetime as dt

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from ..deps import DB, CurrentUser
from ..models import Feedback
from ..schemas import AppConfig, FeedbackIn  # noqa: F401  (AppConfig — javob modeli)
from ..settings_store import load_config

router = APIRouter(tags=["feedback"])

DAILY_LIMIT = 10


@router.post("/api/feedback", status_code=status.HTTP_201_CREATED)
def send_feedback(body: FeedbackIn, user: CurrentUser, db: DB) -> dict[str, bool]:
    """Taklif yoki xato haqida xabar. Faqat admin ko'radi."""
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
    sent = db.scalar(select(func.count(Feedback.id)).where(Feedback.user_id == user.id, Feedback.created_at >= since))
    if (sent or 0) >= DAILY_LIMIT:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Bugun juda ko'p xabar yubordingiz. Ertaga qayta urinib ko'ring.")
    now = dt.datetime.now(dt.timezone.utc)
    db.add(Feedback(user_id=user.id, created_at=now, updated_at=now, **body.model_dump()))
    db.commit()
    return {"ok": True}


@router.get("/api/config", response_model=AppConfig)
def public_config(db: DB) -> AppConfig:
    """Ochiq: qaysi bo'limlar yoqilgan va hozirgi e'lon (kirishdan oldin ham kerak)."""
    return load_config(db)
