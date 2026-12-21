"""Server buyruqlari. Tizimda faqat BITTA admin bo'lishi mumkin.

Admin hisobini yaratish (kuchli parol avtomatik yaratiladi):
    python -m app.cli create-admin admin@intizom.uz
Mavjud foydalanuvchini admin qilish (boshqa admin bo'lmasa):
    python -m app.cli make-admin siz@example.com
Admin parolini unutganda — yangi parol:
    python -m app.cli reset-admin-password
Admin huquqini olish:
    python -m app.cli remove-admin siz@example.com

Docker'da: docker compose exec api python -m app.cli <buyruq> ...
Login va parolni keyin ilovaning Profil sahifasidan o'zgartirasiz.
"""

import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal
from .models import User
from .security import hash_password

CREDENTIALS_FILE = Path(__file__).resolve().parent.parent / "admin-credentials.txt"


def _current_admin(db) -> User | None:
    return db.scalar(select(User).where(User.is_admin.is_(True)))


def _new_password() -> str:
    # 16 belgili, o'qish oson (chalkash belgilarsiz) tasodifiy parol
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(16))


def _save_credentials(email: str, password: str) -> None:
    CREDENTIALS_FILE.write_text(
        "Intizom — admin kirish ma'lumotlari\n"
        f"Login (email): {email}\n"
        f"Parol:         {password}\n\n"
        "Birinchi kirishdan keyin Profil → Hisob xavfsizligi bo'limida parolni o'zgartiring\n"
        "va bu faylni o'chiring.\n",
        encoding="utf-8",
    )


def create_admin(email: str) -> int:
    email = email.strip().lower()
    with SessionLocal() as db:
        admin = _current_admin(db)
        if admin is not None and admin.email != email:
            print(f"Admin allaqachon bor: {admin.email}. Tizimda faqat bitta admin bo'ladi.")
            return 1
        user = db.scalar(select(User).where(User.email == email))
        password = _new_password()
        if user is None:
            user = User(email=email, name="Admin", password_hash=hash_password(password))
            db.add(user)
        else:
            user.password_hash = hash_password(password)
        user.is_admin = True
        user.is_active = True
        db.commit()
    _save_credentials(email, password)
    print(f"Admin tayyor: {email}")
    print(f"Parol: {password}")
    print(f"(Shuningdek faylga yozildi: {CREDENTIALS_FILE})")
    return 0


def reset_admin_password() -> int:
    with SessionLocal() as db:
        admin = _current_admin(db)
        if admin is None:
            print("Admin yo'q. Avval: python -m app.cli create-admin EMAIL")
            return 1
        password = _new_password()
        admin.password_hash = hash_password(password)
        db.commit()
        email = admin.email
    _save_credentials(email, password)
    print(f"Yangi parol ({email}): {password}")
    print(f"(Shuningdek faylga yozildi: {CREDENTIALS_FILE})")
    return 0


def set_admin(email: str, value: bool) -> int:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.strip().lower()))
        if user is None:
            print(f"Topilmadi: {email}. Avval ilovada shu email bilan ro'yxatdan o'ting.")
            return 1
        if value:
            admin = _current_admin(db)
            if admin is not None and admin.id != user.id:
                print(f"Admin allaqachon bor: {admin.email}. Tizimda faqat bitta admin bo'ladi.")
                return 1
            user.is_active = True
        user.is_admin = value
        db.commit()
        print(f"{'Admin qilindi' if value else 'Admin huquqi olindi'}: {user.email} ({user.name})")
        return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "create-admin":
        return create_admin(argv[1])
    if len(argv) == 1 and argv[0] == "reset-admin-password":
        return reset_admin_password()
    if len(argv) == 2 and argv[0] in ("make-admin", "remove-admin"):
        return set_admin(argv[1], argv[0] == "make-admin")
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
