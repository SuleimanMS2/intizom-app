import datetime as dt
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import ApiToken, User
from .security import API_TOKEN_PREFIX, decode_access_token, hash_api_token

bearer = HTTPBearer(auto_error=False)

DB = Annotated[Session, Depends(get_db)]

_ACTIVITY_THROTTLE = dt.timedelta(minutes=5)


def _touch_stale(value: dt.datetime | None, now: dt.datetime) -> bool:
    if value is None:
        return True
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return now - value > _ACTIVITY_THROTTLE


def resolve_user_from_token(db: Session, raw_token: str) -> User | None:
    """JWT yoki `itz_` API kalitidan foydalanuvchini topadi va faollik vaqtini yangilaydi."""
    now = dt.datetime.now(dt.timezone.utc)
    api_token: ApiToken | None = None
    if raw_token.startswith(API_TOKEN_PREFIX):
        api_token = db.scalar(
            select(ApiToken).where(ApiToken.token_hash == hash_api_token(raw_token))
        )
        user = db.get(User, api_token.user_id) if api_token is not None else None
    else:
        user_id = decode_access_token(raw_token)
        user = db.get(User, user_id) if user_id is not None else None

    if user is None or not user.is_active:
        return user

    dirty = False
    if _touch_stale(user.last_seen_at, now):
        user.last_seen_at = now
        dirty = True
    if api_token is not None and _touch_stale(api_token.last_used_at, now):
        api_token.last_used_at = now
        dirty = True
    if dirty:
        db.commit()
    return user


def get_current_user(
    db: DB,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    user = resolve_user_from_token(db, creds.credentials) if creds else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessiya tugagan. Iltimos, qaytadan kiring.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Hisobingiz bloklangan. Administrator bilan bog'laning.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_session_user(
    user: CurrentUser,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    """Faqat brauzer/ilova JWT sessiyasiga ruxsat (API kalit bilan boshqa kalit yaratilmaydi)."""
    if creds and creds.credentials.startswith(API_TOKEN_PREFIX):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Bu amal uchun ilovaga qayta kirib, asosiy sessiyadan foydalaning.",
        )
    return user


SessionUser = Annotated[User, Depends(get_session_user)]


def get_admin_user(user: CurrentUser) -> User:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu bo'lim faqat administrator uchun")
    return user


AdminUser = Annotated[User, Depends(get_admin_user)]
