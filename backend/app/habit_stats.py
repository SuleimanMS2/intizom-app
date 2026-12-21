"""Odat statistikasi: seriya (streak), eng uzun seriya va 30 kunlik foiz.

Qoidalar:
- Rejada bo'lmagan kun seriyani uzmaydi.
- Bugun hali bajarilmagan bo'lsa ham seriya uzilmaydi (kun tugamagan).
- Rejada bo'lmagan kunda bajarilsa, bu ham seriyaga qo'shiladi (bonus).
"""

import datetime as dt
from dataclasses import dataclass

ONE_DAY = dt.timedelta(days=1)


@dataclass(frozen=True)
class HabitStats:
    current_streak: int
    best_streak: int
    total_done: int
    rate_30: float


def compute_stats(
    weekdays: set[int], start: dt.date, done: set[dt.date], today: dt.date
) -> HabitStats:
    done = {d for d in done if d <= today}
    first = min([start, *done])

    def scheduled(d: dt.date) -> bool:
        return d.weekday() in weekdays

    current = 0
    d = today
    while d >= first:
        if d in done:
            current += 1
        elif scheduled(d) and d != today:
            break
        d -= ONE_DAY

    best = run = 0
    d = first
    while d <= today:
        if d in done:
            run += 1
            best = max(best, run)
        elif scheduled(d) and d != today:
            run = 0
        d += ONE_DAY

    planned = hit = 0
    d = max(start, today - dt.timedelta(days=29))
    while d <= today:
        if scheduled(d):
            if d in done:
                planned += 1
                hit += 1
            elif d != today:
                planned += 1
        d += ONE_DAY

    rate = round(hit / planned, 3) if planned else 0.0
    return HabitStats(current, best, len(done), rate)
