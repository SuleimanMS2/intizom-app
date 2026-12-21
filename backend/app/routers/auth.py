from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from ..config import settings
from ..deps import DB, CurrentUser
from ..email_check import check_signup_email
from ..models import User
from ..schemas import AuthOut, EmailChange, LoginIn, PasswordChange, RegisterIn, UserOut, UserUpdate
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _ensure_real_email(email: str) -> None:
    problem = check_signup_email(email, dns=settings.email_dns_check)
    if problem:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, problem)


def _auth_response(user: User) -> AuthOut:
    return AuthOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/register", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: DB) -> AuthOut:
    email = body.email.lower()
    _ensure_real_email(email)
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Bu email bilan allaqachon ro'yxatdan o'tilgan"
        )
    user = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return _auth_response(user)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, db: DB) -> AuthOut:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email yoki parol noto'g'ri")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hisobingiz bloklangan. Administrator bilan bog'laning.")
    return _auth_response(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: CurrentUser, db: DB) -> User:
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(user)
    return user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordChange, user: CurrentUser, db: DB) -> None:
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Joriy parol noto'g'ri")
    user.password_hash = hash_password(body.new_password)
    db.commit()


@router.post("/email", response_model=UserOut)
def change_email(body: EmailChange, user: CurrentUser, db: DB) -> User:
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Joriy parol noto'g'ri")
    email = body.email.lower()
    if email != user.email:
        _ensure_real_email(email)
    if email != user.email and db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu email bilan allaqachon ro'yxatdan o'tilgan")
    user.email = email
    db.commit()
    db.refresh(user)
    return user
