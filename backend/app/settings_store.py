"""Admin boshqaradigan umumiy sozlamalar (bo'limlar va e'lon)."""

import datetime as dt

from sqlalchemy.orm import Session

from .models import AppSetting
from .schemas import AppConfig

KEY = "app_config"


def load_config(db: Session) -> AppConfig:
    row = db.get(AppSetting, KEY)
    if row is None:
        return AppConfig()
    try:
        return AppConfig.model_validate_json(row.value)
    except ValueError:
        return AppConfig()


def save_config(db: Session, cfg: AppConfig) -> AppConfig:
    prev = load_config(db)
    # E'lon matni yoki holati o'zgarsa — versiya oshadi (yopgan foydalanuvchilarga yana chiqadi)
    if cfg.announcement.model_dump(exclude={"version"}) != prev.announcement.model_dump(exclude={"version"}):
        cfg.announcement.version = prev.announcement.version + 1
    else:
        cfg.announcement.version = prev.announcement.version
    row = db.get(AppSetting, KEY)
    if row is None:
        row = AppSetting(key=KEY)
        db.add(row)
    row.value = cfg.model_dump_json()
    row.updated_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    return cfg
