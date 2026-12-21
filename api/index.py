"""Vercel uchun kirish nuqtasi: FastAPI ilovasi serverless funksiya sifatida.

vercel.json barcha /api/* so'rovlarini shu faylga yo'naltiradi; FastAPI esa
asl manzil bo'yicha (masalan, /api/habits) marshrutni o'zi topadi.
"""

import os
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

# Server sanasi (masalan, "bugun") O'zbekiston vaqti bo'yicha hisoblansin
os.environ.setdefault("TZ", "Asia/Tashkent")
if hasattr(time, "tzset"):
    time.tzset()


def _migrate() -> None:
    """Sovuq ishga tushishda bazani oxirgi migratsiyaga keltiradi.

    Bir vaqtda bir nechta nusxa ishga tushsa, Postgres advisory lock tufayli
    migratsiyani faqat bittasi bajaradi, qolganlari kutib turadi.
    """
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from app.database import engine, is_sqlite

    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    if is_sqlite:
        command.upgrade(cfg, "head")
        return
    with engine.connect() as conn:
        conn.execute(text("SELECT pg_advisory_lock(728341)"))
        try:
            command.upgrade(cfg, "head")
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(728341)"))
            conn.commit()


_migrate()

from app.main import app  # noqa: E402  — Vercel shu "app" obyektini ishga tushiradi

__all__ = ["app"]
