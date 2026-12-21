import datetime as dt

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..deps import DB, CurrentUser
from ..models import PrayerLog
from ..prayer import DEFAULT_REGION, PRAYERS, REGIONS, jamoat_months, jamoat_times, prayer_times
from ..schemas import PrayerDayOut, RegionOut

router = APIRouter(prefix="/api/prayer", tags=["prayer"])


@router.get("/regions", response_model=list[RegionOut])
def list_regions() -> list[RegionOut]:
    return [RegionOut(key=r.key, name=r.name, jamoat_months=jamoat_months(r.key)) for r in REGIONS.values()]


@router.get("/day", response_model=PrayerDayOut)
def prayer_day(
    user: CurrentUser, db: DB, date: dt.date | None = None, region: str | None = None
) -> PrayerDayOut:
    """Kun uchun namoz vaqtlari va o'qilganlar. `region` berilmasa — profil hududi."""
    day = date or dt.date.today()
    key = region if region in REGIONS else (user.region if user.region in REGIONS else DEFAULT_REGION)
    done = db.scalars(
        select(PrayerLog.prayer).where(PrayerLog.user_id == user.id, PrayerLog.date == day)
    ).all()
    return PrayerDayOut(
        date=day,
        region=key,
        region_name=REGIONS[key].name,
        times=prayer_times(day, key),
        jamoat=jamoat_times(day, key),
        done=[p for p in PRAYERS if p in set(done)],
        is_friday=day.weekday() == 4,
    )


def _check_prayer(prayer: str) -> None:
    if prayer not in PRAYERS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bunday namoz yo'q")


@router.put("/logs/{day}/{prayer}", status_code=status.HTTP_204_NO_CONTENT)
def mark_prayer(day: dt.date, prayer: str, user: CurrentUser, db: DB) -> None:
    _check_prayer(prayer)
    if day > dt.date.today() + dt.timedelta(days=1):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kelajakdagi kun uchun belgilab bo'lmaydi")
    exists = db.scalar(
        select(PrayerLog.id).where(
            PrayerLog.user_id == user.id, PrayerLog.date == day, PrayerLog.prayer == prayer
        )
    )
    if exists is None:
        db.add(PrayerLog(user_id=user.id, date=day, prayer=prayer))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()


@router.delete("/logs/{day}/{prayer}", status_code=status.HTTP_204_NO_CONTENT)
def unmark_prayer(day: dt.date, prayer: str, user: CurrentUser, db: DB) -> None:
    _check_prayer(prayer)
    log = db.scalar(
        select(PrayerLog).where(
            PrayerLog.user_id == user.id, PrayerLog.date == day, PrayerLog.prayer == prayer
        )
    )
    if log is not None:
        db.delete(log)
        db.commit()
