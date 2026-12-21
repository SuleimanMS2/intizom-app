import os
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Sozlamalar backend/.env faylidan yoki muhit o'zgaruvchilaridan o'qiladi."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # .env da DATABASE_URL bo'lmasa, lokal SQLite fayl ishlatiladi
    database_url: str = f"sqlite:///{(BASE_DIR / 'intizom.db').as_posix()}"
    secret_key: str = "dev-secret-change-me"
    access_token_expire_days: int = 30
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Ro'yxatdan o'tishda email domeni DNS orqali tekshiriladi (testlarda o'chiriladi)
    email_dns_check: bool = True

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, v: str) -> str:
        # Neon / Vercel "postgres://..." yoki "postgresql://..." beradi — psycopg 3 drayveriga o'tkazamiz
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v


# Vercel serverless muhitida ishlayaptimi (u yerda VERCEL=1 o'rnatiladi)
ON_VERCEL = bool(os.environ.get("VERCEL"))

settings = Settings()

if ON_VERCEL and settings.secret_key == "dev-secret-change-me":
    raise RuntimeError("Vercel'da SECRET_KEY muhit o'zgaruvchisini o'rnating")
