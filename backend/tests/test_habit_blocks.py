"""Odat vaqt bloki: odatiy blok, alohida kunni siljitish va hafta oralig'i."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.conftest import register

MON, TUE, WED, THU, FRI, SAT = (
    "2026-11-30",
    "2026-12-01",
    "2026-12-02",
    "2026-12-03",
    "2026-12-04",
    "2026-12-05",
)


def _create(client, h, **extra):
    body = {
        "name": "Kitob o'qish",
        "days": [0, 1, 2, 3, 4],
        "start_date": MON,
        "block_start": "20:00",
        "block_minutes": 30,
        **extra,
    }
    r = client.post("/api/habits", headers=h, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def _day(client, h, day):
    lst = client.get(
        "/api/habits", headers=h, params={"date": day, "today": day}
    ).json()
    assert len(lst) == 1
    return lst[0]


def test_moving_one_day_keeps_other_days(client):
    h = register(client)
    habit = _create(client, h)
    assert habit["block_start"] == "20:00" and habit["block_minutes"] == 30

    # Ish kunlari 5 × 30 daqiqa = 2 soat 30 daqiqa
    week = [_day(client, h, d) for d in (MON, TUE, WED, THU, FRI)]
    assert sum(d["day_block_minutes"] for d in week) == 150
    assert all(
        d["day_block_start"] == "20:00" and not d["day_block_moved"] for d in week
    )

    r = client.put(
        f"/api/habits/{habit['id']}/blocks/{WED}",
        headers=h,
        json={"block_start": "21:00", "block_minutes": 30},
    )
    assert r.status_code == 200, r.text
    assert (
        r.json()["day_block_start"] == "21:00" and r.json()["day_block_moved"] is True
    )
    # Takroriy chaqiruv xavfsiz
    r = client.put(
        f"/api/habits/{habit['id']}/blocks/{WED}",
        headers=h,
        json={"block_start": "21:00", "block_minutes": 30},
    )
    assert r.status_code == 200

    for d in (MON, TUE, THU, FRI):
        assert _day(client, h, d)["day_block_start"] == "20:00"
    wed = _day(client, h, WED)
    assert wed["day_block_start"] == "21:00" and wed["block_start"] == "20:00"

    blocks = client.get(
        "/api/habits/blocks", headers=h, params={"start": MON, "end": FRI}
    ).json()
    assert blocks == [
        {
            "habit_id": habit["id"],
            "date": WED,
            "block_start": "21:00",
            "block_minutes": 30,
        }
    ]

    # Bajarildi belgisi va seriya vaqt blokidan mustaqil
    r = client.put(
        f"/api/habits/{habit['id']}/logs/{WED}", headers=h, params={"today": WED}
    )
    assert r.json()["done"] is True and r.json()["day_block_start"] == "21:00"

    r = client.delete(
        f"/api/habits/{habit['id']}/blocks/{WED}", headers=h, params={"today": WED}
    )
    assert r.status_code == 200
    assert (
        r.json()["day_block_start"] == "20:00" and r.json()["day_block_moved"] is False
    )
    assert (
        client.get(
            "/api/habits/blocks", headers=h, params={"start": MON, "end": FRI}
        ).json()
        == []
    )


def test_override_equal_to_default_is_not_stored(client):
    h = register(client)
    habit = _create(client, h)
    r = client.put(
        f"/api/habits/{habit['id']}/blocks/{TUE}",
        headers=h,
        json={"block_start": "06:15", "block_minutes": 45},
    )
    assert r.json()["day_block_moved"] is True
    r = client.put(
        f"/api/habits/{habit['id']}/blocks/{TUE}",
        headers=h,
        json={"block_start": "20:00", "block_minutes": 30},
    )
    assert r.json()["day_block_moved"] is False
    assert (
        client.get(
            "/api/habits/blocks", headers=h, params={"start": MON, "end": FRI}
        ).json()
        == []
    )


def test_unscheduled_day_and_validation(client):
    h = register(client)
    habit = _create(client, h)
    hid = habit["id"]

    # Shanba jadvalda yo'q: blok ham yo'q, siljitib ham bo'lmaydi
    sat = _day(client, h, SAT)
    assert sat["scheduled"] is False and sat["day_block_start"] is None
    r = client.put(
        f"/api/habits/{hid}/blocks/{SAT}",
        headers=h,
        json={"block_start": "10:00", "block_minutes": 30},
    )
    assert r.status_code == 400
    # start_date dan oldingi kun
    r = client.put(
        f"/api/habits/{hid}/blocks/2026-11-27",
        headers=h,
        json={"block_start": "10:00", "block_minutes": 30},
    )
    assert r.status_code == 400

    for bad in (
        {"block_start": "24:00", "block_minutes": 30},
        {"block_start": "7:00", "block_minutes": 30},
        {"block_start": "10:00", "block_minutes": 4},
        {"block_start": "10:00", "block_minutes": 721},
        {"block_start": "10:00"},
    ):
        assert (
            client.put(
                f"/api/habits/{hid}/blocks/{MON}", headers=h, json=bad
            ).status_code
            == 422
        )

    # Yaratishda boshlanish va davomiylik birga beriladi
    for extra in ({"block_minutes": None}, {"block_start": None}):
        body = {
            "name": "Yugurish",
            "block_start": "06:00",
            "block_minutes": 20,
            **extra,
        }
        assert client.post("/api/habits", headers=h, json=body).status_code == 422

    # Oraliq cheklovi
    assert (
        client.get(
            "/api/habits/blocks", headers=h, params={"start": FRI, "end": MON}
        ).status_code
        == 400
    )
    assert (
        client.get(
            "/api/habits/blocks",
            headers=h,
            params={"start": "2026-01-01", "end": "2026-12-31"},
        ).status_code
        == 400
    )


def test_habit_without_block_stays_compatible(client):
    h = register(client)
    r = client.post(
        "/api/habits", headers=h, json={"name": "Suv ichish", "start_date": MON}
    )
    assert r.status_code == 201
    out = r.json()
    assert out["block_start"] is None and out["block_minutes"] is None
    assert out["day_block_start"] is None and out["day_block_moved"] is False

    # Faqat davomiylik berilsa, juftlik to'liq emas
    r = client.patch(f"/api/habits/{out['id']}", headers=h, json={"block_minutes": 15})
    assert r.status_code == 422
    assert (
        client.get("/api/habits", headers=h, params={"date": MON}).json()[0][
            "block_minutes"
        ]
        is None
    )

    r = client.patch(
        f"/api/habits/{out['id']}",
        headers=h,
        json={"block_start": "07:30", "block_minutes": 15},
    )
    assert r.status_code == 200 and r.json()["block_start"] == "07:30"
    # Davomiylikning o'zini o'zgartirish
    r = client.patch(f"/api/habits/{out['id']}", headers=h, json={"block_minutes": 25})
    assert r.json()["block_start"] == "07:30" and r.json()["block_minutes"] == 25
    # Boshqa maydon o'zgarganda blok saqlanadi
    r = client.patch(f"/api/habits/{out['id']}", headers=h, json={"name": "Suv"})
    assert r.json()["block_start"] == "07:30" and r.json()["name"] == "Suv"


def test_clearing_block_removes_day_moves(client):
    h = register(client)
    habit = _create(client, h)
    hid = habit["id"]
    client.put(
        f"/api/habits/{hid}/blocks/{THU}",
        headers=h,
        json={"block_start": "22:00", "block_minutes": 30},
    )

    r = client.patch(f"/api/habits/{hid}", headers=h, json={"block_start": None})
    assert r.status_code == 200
    assert r.json()["block_start"] is None and r.json()["block_minutes"] is None
    assert (
        client.get(
            "/api/habits/blocks", headers=h, params={"start": MON, "end": FRI}
        ).json()
        == []
    )
    assert _day(client, h, THU)["day_block_start"] is None


def test_day_removed_from_schedule_hides_move(client):
    h = register(client)
    habit = _create(client, h)
    hid = habit["id"]
    client.put(
        f"/api/habits/{hid}/blocks/{FRI}",
        headers=h,
        json={"block_start": "18:00", "block_minutes": 30},
    )

    client.patch(f"/api/habits/{hid}", headers=h, json={"days": [0, 1, 2, 3]})
    assert (
        client.get(
            "/api/habits/blocks", headers=h, params={"start": MON, "end": FRI}
        ).json()
        == []
    )
    assert _day(client, h, FRI)["day_block_start"] is None

    # Juma qaytsa, siljitilgan vaqt yana amal qiladi
    client.patch(f"/api/habits/{hid}", headers=h, json={"days": [0, 1, 2, 3, 4]})
    assert _day(client, h, FRI)["day_block_start"] == "18:00"


def test_blocks_are_private_and_deleted_with_habit(client):
    ali = register(client)
    vali = register(client, "vali@example.com")
    habit = _create(client, ali)
    hid = habit["id"]
    client.put(
        f"/api/habits/{hid}/blocks/{MON}",
        headers=ali,
        json={"block_start": "05:00", "block_minutes": 30},
    )

    body = {"block_start": "09:00", "block_minutes": 30}
    assert (
        client.put(
            f"/api/habits/{hid}/blocks/{TUE}", headers=vali, json=body
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/habits/{hid}/blocks/{MON}", headers=vali).status_code
        == 404
    )
    assert (
        client.get(
            "/api/habits/blocks", headers=vali, params={"start": MON, "end": FRI}
        ).json()
        == []
    )
    assert (
        client.get(
            "/api/habits/blocks", headers=ali, params={"start": MON, "end": FRI}
        ).json()
        != []
    )

    assert client.delete(f"/api/habits/{hid}", headers=ali).status_code == 204
    assert (
        client.get(
            "/api/habits/blocks", headers=ali, params={"start": MON, "end": FRI}
        ).json()
        == []
    )


def test_migration_upgrade_and_downgrade():
    backend = Path(__file__).resolve().parent.parent
    db = Path(tempfile.mkdtemp()) / "migrate.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}"}

    def alembic(*args):
        r = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=backend,
            env=env,
            capture_output=True,
            check=False,
            text=True,
        )
        assert r.returncode == 0, r.stderr
        return r.stdout

    alembic("upgrade", "head")
    alembic("downgrade", "-1")
    alembic("upgrade", "head")
    assert "a8c4e2f19b30" in alembic("current")
