"""Namoz vaqtlarini astronomik hisoblash (O'zbekiston uchun).

Ikki xil vaqt bor:
1. Kirish vaqti (bomdodda — azon) — Quyosh holatidan hisoblanadi (praytimes.org usuli,
   Asr — Hanafiy). Har bir hudud o'z koordinatasi bilan hisoblanadi.
   Tekshirilgan: Toshkent (namoz-vaqti.uz, 60 kun, farq <= 1 daqiqa) va
   Buxoro viloyati rasmiy jadvali (2026-noyabr: quyosh chiqishi 30/30 aynan,
   bomdod <= 1 daqiqa) — tests/test_prayer.py.
2. Jamoat vaqti — masjidda o'qiladigan vaqt. Uni idora har hafta (Juma) qaror
   bilan belgilaydi (masalan, Buxoroda peshin doim 13:10), formula yo'q. Shuning
   uchun rasmiy jadvaldan ma'lumot sifatida olinadi: app/data/jamoat/<hudud>/<YYYY-MM>.csv

Kirish vaqtlari yildan-yilga deyarli o'zgarmaydi, shuning uchun har gal hisoblanadi.
"""

import csv
import datetime as dt
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

TZ_HOURS = 5  # O'zbekiston: UTC+5, yozgi vaqt yo'q

PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")


@dataclass(frozen=True)
class Region:
    key: str
    name: str
    lat: float
    lng: float


# 14 ta hudud markazlari
REGIONS: dict[str, Region] = {
    r.key: r
    for r in (
        Region("toshkent-sh", "Toshkent shahri", 41.2995, 69.2401),
        Region("toshkent-v", "Toshkent viloyati (Nurafshon)", 41.0167, 69.3417),
        Region("andijon", "Andijon", 40.7821, 72.3442),
        Region("fargona", "Farg'ona", 40.3864, 71.7864),
        Region("namangan", "Namangan", 40.9983, 71.6726),
        Region("sirdaryo", "Sirdaryo (Guliston)", 40.4897, 68.7842),
        Region("jizzax", "Jizzax", 40.1158, 67.8422),
        Region("samarqand", "Samarqand", 39.6542, 66.9597),
        Region("qashqadaryo", "Qashqadaryo (Qarshi)", 38.8606, 65.7891),
        Region("surxondaryo", "Surxondaryo (Termiz)", 37.2242, 67.2783),
        Region("navoiy", "Navoiy", 40.0844, 65.3792),
        Region("buxoro", "Buxoro", 39.7681, 64.4556),
        Region("xorazm", "Xorazm (Urganch)", 41.5500, 60.6333),
        Region("qoraqalpogiston", "Qoraqalpog'iston (Nukus)", 42.4600, 59.6000),
    )
}
DEFAULT_REGION = "toshkent-sh"


@dataclass(frozen=True)
class Method:
    fajr_angle: float = 15.0
    isha_angle: float = 15.0
    asr_factor: float = 2.0  # Hanafiy
    # Daqiqalarda tuzatishlar (ehtiyot daqiqalari)
    fajr_min: float = 0.0
    sunrise_min: float = 0.0
    dhuhr_min: float = 0.0
    asr_min: float = 0.0
    maghrib_min: float = 0.0
    isha_min: float = 0.0


# Rasmiy jadvalga moslangan sozlamalar (Toshkent 60 kun, Buxoro 30 kun bilan
# solishtirilgan). Shomga rasmiy jadvalda ~4 daqiqa ehtiyot vaqti qo'shilgan.
UZ_METHOD = Method(
    fajr_angle=15.6,
    isha_angle=15.6,
    asr_factor=2.0,
    fajr_min=0.9,
    sunrise_min=0.1,
    maghrib_min=3.8,
    isha_min=-0.7,
)


# ---------- Trigonometriya (gradusda) ----------

def _sin(d: float) -> float:
    return math.sin(math.radians(d))


def _cos(d: float) -> float:
    return math.cos(math.radians(d))


def _tan(d: float) -> float:
    return math.tan(math.radians(d))


def _asin(x: float) -> float:
    return math.degrees(math.asin(x))


def _acos(x: float) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, x))))


def _atan2(y: float, x: float) -> float:
    return math.degrees(math.atan2(y, x))


def _acot(x: float) -> float:
    return math.degrees(math.atan(1 / x))


def _fix(a: float, b: float) -> float:
    a = a - b * math.floor(a / b)
    return a + b if a < 0 else a


def _julian(d: dt.date) -> float:
    y, m = d.year, d.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d.day + b - 1524.5


def _sun_position(jd: float) -> tuple[float, float]:
    """(og'ish gradusda, vaqt tenglamasi soatda)"""
    d = jd - 2451545.0
    g = _fix(357.529 + 0.98560028 * d, 360)
    q = _fix(280.459 + 0.98564736 * d, 360)
    lam = _fix(q + 1.915 * _sin(g) + 0.020 * _sin(2 * g), 360)
    e = 23.439 - 0.00000036 * d
    ra = _atan2(_cos(e) * _sin(lam), _cos(lam)) / 15
    eqt = q / 15 - _fix(ra, 24)
    decl = _asin(_sin(e) * _sin(lam))
    return decl, eqt


def compute_hours(day: dt.date, lat: float, lng: float, m: Method = UZ_METHOD) -> dict[str, float]:
    """Mahalliy vaqt bo'yicha soatlarda (masalan 12.5 = 12:30)."""
    jd = _julian(day) - lng / (15 * 24)

    def mid_day(t: float) -> float:
        _, eqt = _sun_position(jd + t)
        return _fix(12 - eqt, 24)

    def sun_angle_time(angle: float, t: float, ccw: bool = False) -> float:
        decl, _ = _sun_position(jd + t)
        noon = mid_day(t)
        x = (-_sin(angle) - _sin(decl) * _sin(lat)) / (_cos(decl) * _cos(lat))
        h = _acos(x) / 15
        return noon - h if ccw else noon + h

    def asr_time(factor: float, t: float) -> float:
        decl, _ = _sun_position(jd + t)
        angle = -_acot(factor + _tan(abs(lat - decl)))
        return sun_angle_time(angle, t)

    # Boshlang'ich taxmin (kun ulushida), so'ng 2 marta aniqlashtirish
    times = {"fajr": 5.0, "sunrise": 6.0, "dhuhr": 12.0, "asr": 13.0, "sunset": 18.0, "isha": 18.0}
    for _ in range(2):
        p = {k: v / 24 for k, v in times.items()}
        times = {
            "fajr": sun_angle_time(m.fajr_angle, p["fajr"], ccw=True),
            "sunrise": sun_angle_time(0.833, p["sunrise"], ccw=True),
            "dhuhr": mid_day(p["dhuhr"]),
            "asr": asr_time(m.asr_factor, p["asr"]),
            "sunset": sun_angle_time(0.833, p["sunset"]),
            "isha": sun_angle_time(m.isha_angle, p["isha"]),
        }

    shift = TZ_HOURS - lng / 15
    return {
        "fajr": times["fajr"] + shift + m.fajr_min / 60,
        "sunrise": times["sunrise"] + shift + m.sunrise_min / 60,
        "dhuhr": times["dhuhr"] + shift + m.dhuhr_min / 60,
        "asr": times["asr"] + shift + m.asr_min / 60,
        "maghrib": times["sunset"] + shift + m.maghrib_min / 60,
        "isha": times["isha"] + shift + m.isha_min / 60,
    }


def prayer_minutes(day: dt.date, region_key: str) -> dict[str, int]:
    """Kirish vaqtlari, kun boshidan daqiqalarda: fajr, sunrise, dhuhr, asr, maghrib, isha."""
    region = REGIONS.get(region_key) or REGIONS[DEFAULT_REGION]
    hours = compute_hours(day, region.lat, region.lng)
    return {k: math.floor(v * 60 + 0.5) for k, v in hours.items()}


def hhmm(minutes: int) -> str:
    minutes %= 24 * 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def prayer_times(day: dt.date, region_key: str) -> dict[str, str]:
    return {k: hhmm(v) for k, v in prayer_minutes(day, region_key).items()}


# ---------- Jamoat vaqtlari (rasmiy jadvaldan) ----------

JAMOAT_DIR = Path(__file__).resolve().parent / "data" / "jamoat"


@lru_cache(maxsize=64)
def _load_month(region_key: str, year: int, month: int) -> dict[int, dict[str, str]]:
    path = JAMOAT_DIR / region_key / f"{year:04d}-{month:02d}.csv"
    if not path.exists():
        return {}
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    rows = csv.DictReader(lines)
    return {int(r["day"]): {p: r[p].strip() for p in PRAYERS} for r in rows}


def jamoat_times(day: dt.date, region_key: str) -> dict[str, str] | None:
    """Rasmiy jadvalda bo'lsa — jamoat vaqtlari, aks holda None."""
    return _load_month(region_key, day.year, day.month).get(day.day)


def jamoat_months(region_key: str) -> list[str]:
    folder = JAMOAT_DIR / region_key
    return sorted(p.stem for p in folder.glob("*.csv")) if folder.exists() else []
