import datetime as dt

from app.prayer import REGIONS, jamoat_months, jamoat_times, prayer_times
from tests.official_tashkent import OFFICIAL


def _min(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def test_tashkent_matches_official_within_one_minute():
    worst = 0
    exact = 0
    total = 0
    for day, official in OFFICIAL:
        ours = prayer_times(day, "toshkent-sh")
        for key, value in official.items():
            diff = abs(_min(ours[key]) - _min(value))
            worst = max(worst, diff)
            exact += diff == 0
            total += 1
    assert worst <= 1
    assert exact / total > 0.8


# Buxoro viloyati rasmiy jadvali, 2026-noyabr: bomdod azoni va quyosh chiqishi
BUXORO_AZON = "5:53 5:54 5:55 5:56 5:57 5:58 5:59 6:00 6:01 6:02 6:03 6:04 6:05 6:06 6:07 6:08 6:09 6:10 6:11 6:12 6:13 6:14 6:15 6:16 6:17 6:17 6:18 6:19 6:20 6:21".split()
BUXORO_SUN = "7:11 7:12 7:13 7:14 7:15 7:16 7:17 7:19 7:20 7:21 7:22 7:23 7:24 7:25 7:27 7:28 7:29 7:30 7:31 7:32 7:33 7:34 7:35 7:37 7:38 7:39 7:40 7:41 7:42 7:43".split()


def test_bukhara_matches_regional_official_table():
    for i in range(30):
        ours = prayer_times(dt.date(2026, 11, i + 1), "buxoro")
        assert ours["sunrise"].lstrip("0") == BUXORO_SUN[i], (i + 1, ours["sunrise"])
        assert abs(_min(ours["fajr"]) - _min(BUXORO_AZON[i])) <= 1, (i + 1, ours["fajr"])


def test_bukhara_jamoat_times_from_official_table():
    assert jamoat_months("buxoro") == ["2026-11", "2026-12"]
    assert jamoat_times(dt.date(2026, 11, 18), "buxoro") == {
        "fajr": "06:55", "dhuhr": "13:10", "asr": "16:00", "maghrib": "17:35", "isha": "19:20",
    }
    assert jamoat_times(dt.date(2026, 12, 18), "buxoro") == {
        "fajr": "07:00", "dhuhr": "13:10", "asr": "16:00", "maghrib": "17:25", "isha": "19:00",
    }
    # Juma kuni yangilanadi
    assert jamoat_times(dt.date(2026, 11, 20), "buxoro")["fajr"] == "07:00"
    assert jamoat_times(dt.date(2026, 12, 25), "buxoro")["maghrib"] == "17:30"
    # Jadval yo'q oy yoki hudud — None (taxmin qilinmaydi)
    assert jamoat_times(dt.date(2027, 1, 1), "buxoro") is None
    assert jamoat_times(dt.date(2026, 11, 18), "toshkent-sh") is None


def test_jamoat_is_never_before_entry_time():
    # Shomda rasmiy jadval Juma kunlari 5 daqiqalik qadamda yangilanadi, UZ_METHOD esa +3.8 daq ehtiyot
    # qo'shadi — shu sababli Payshanba/Chorshanba kunlari 1 daqiqa farq (masalan 17:25 vs 17:26) bo'lishi mumkin.
    for year, month, days in ((2026, 11, 30), (2026, 12, 31)):
        for i in range(days):
            day = dt.date(year, month, i + 1)
            entry, jam = prayer_times(day, "buxoro"), jamoat_times(day, "buxoro")
            for p in jam:
                tol = 1 if p == "maghrib" else 0
                assert _min(jam[p]) + tol >= _min(entry[p]), (day, p, jam[p], entry[p])


def test_times_are_ordered_all_year():
    day = dt.date(2027, 1, 1)
    for _ in range(365):
        for key in REGIONS:
            t = [_min(v) for v in prayer_times(day, key).values()]
            assert t == sorted(t), (day, key)
        day += dt.timedelta(days=1)
