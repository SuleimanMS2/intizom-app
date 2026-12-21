"""Admin statistikasi: /api/admin/analytics."""

import datetime as dt

from conftest import register

from app.database import SessionLocal
from app.models import FinanceEntry, FocusSession, PrayerLog, QazaLog, Task, User

TZ = dt.timezone(dt.timedelta(hours=5))


def _make_admin(email: str):
    from app.cli import set_admin

    assert set_admin(email, True) == 0


def _user_id(email: str) -> int:
    with SessionLocal() as db:
        return db.query(User).filter_by(email=email).one().id


def test_analytics_requires_admin(client):
    user = register(client, "ali@example.com")
    assert client.get("/api/admin/analytics").status_code == 401
    assert client.get("/api/admin/analytics", headers=user).status_code == 403


def test_analytics_counts_and_daily_points(client):
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")
    ali = register(client, "ali@example.com")
    vali = register(client, "vali@example.com")
    old = register(client, "old@example.com")
    ali_id, vali_id, old_id = _user_id("ali@example.com"), _user_id("vali@example.com"), _user_id("old@example.com")

    today = dt.datetime.now(TZ).date()
    habit = client.post("/api/habits", headers=ali, json={"name": "Suv"}).json()
    assert client.put(f"/api/habits/{habit['id']}/logs/{today}", headers=ali, params={"today": str(today)}).status_code == 200
    task = client.post("/api/tasks", headers=ali, json={"title": "Kitob", "date": str(today)}).json()
    client.patch(f"/api/tasks/{task['id']}", headers=ali, json={"done": True})
    client.post("/api/notes", headers=vali, json={"title": "Bozor"})
    client.post("/api/feedback", headers=vali, json={"message": "Zo'r ilova"})

    now = dt.datetime.now(dt.timezone.utc)
    three_days_ago = now - dt.timedelta(days=3)
    with SessionLocal() as db:
        db.add(FocusSession(user_id=vali_id, date=today, started_at=now, minutes=25))
        db.add(FinanceEntry(user_id=ali_id, kind="expense", amount=15000, date=today))
        db.add(PrayerLog(user_id=vali_id, date=today, prayer="fajr"))
        db.add(QazaLog(user_id=vali_id, prayer="fajr", kind="done", delta=3))
        db.add(QazaLog(user_id=vali_id, prayer="fajr", kind="done", delta=-1))  # bekor qilingan
        # 3 kun oldin qo'shilgan vazifa va 40 kun oldin ro'yxatdan o'tgan foydalanuvchi
        db.add(Task(user_id=old_id, title="Eski", date=today, created_at=three_days_ago))
        db.get(User, old_id).created_at = now - dt.timedelta(days=40)
        db.get(User, old_id).prayer_mode = True
        db.get(User, old_id).region = "buxoro"
        db.commit()

    r = client.get("/api/admin/analytics", headers=admin, params={"range": 7})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["range"] == 7 and s["today"] == str(today)
    assert len(s["days"]) == 7 and s["days"][-1]["day"] == str(today)

    assert s["users_total"] == 4
    assert s["users_new"] == 3  # eski foydalanuvchi 7 kunlik davrga kirmaydi
    assert s["today_signups"] == 3
    assert s["online"] >= 3 and s["today_seen"] >= 3

    # Bugun: ali — odat, vazifa, moliya; vali — qayd, fokus, namoz, qazo
    point = s["days"][-1]
    assert point == {"day": str(today), "active": 2, "actions": 7, "signups": 3}
    assert s["today_actions"] == 7
    past = next(d for d in s["days"] if d["day"] == str((three_days_ago.astimezone(TZ)).date()))
    assert past["active"] == 1 and past["actions"] == 1
    assert s["users_active"] == 3 and s["actions"] == 8

    features = {f["key"]: f["value"] for f in s["features"]}
    assert features == {"habits": 1, "tasks": 2, "focus": 1, "finance": 1, "notes": 1, "prayer": 1, "qaza": 1}
    assert s["features"][0]["key"] == "tasks"  # eng ko'p ishlatilgani birinchi

    top = s["top_users"]
    assert top[0]["value"] == 4 and {t["label"] for t in top} == {"Ali"}
    assert {t["key"] for t in top} == {str(ali_id), str(vali_id), str(old_id)}
    assert s["regions"] == [{"key": "buxoro", "label": "", "value": 1}]

    u = s["usage"]
    assert u["habits_active"] == 1 and u["habit_checkins"] == 1
    assert u["tasks_created"] == 2 and u["tasks_done"] == 1
    assert u["focus_sessions"] == 1 and u["focus_minutes"] == 25
    assert u["finance_entries"] == 1 and u["notes_total"] == 1 and u["notes_created"] == 1
    assert u["prayers_marked"] == 1 and u["prayer_mode_users"] == 1
    assert u["qaza_done"] == 2
    assert u["feedback_total"] == 1 and u["feedback_new"] == 1 and u["feedback_period"] == 1

    recent = s["recent_users"]
    assert [x["email"] for x in recent] == ["vali@example.com", "ali@example.com", "boss@example.com", "old@example.com"]
    assert next(x for x in recent if x["email"] == "ali@example.com")["habits"] == 1

    # 90 kunlik davrda eski foydalanuvchi ham yangi hisoblanadi
    s90 = client.get("/api/admin/analytics", headers=admin, params={"range": 90}).json()
    assert len(s90["days"]) == 90 and s90["users_new"] == 4

    # Faqat 7, 30, 90
    assert client.get("/api/admin/analytics", headers=admin, params={"range": 14}).status_code == 422
    assert client.get("/api/admin/analytics", headers=admin).json()["range"] == 30


def test_analytics_empty_database(client):
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")
    s = client.get("/api/admin/analytics", headers=admin).json()
    assert s["users_total"] == 1 and s["actions"] == 0 and s["users_active"] == 0
    assert all(d["active"] == 0 and d["actions"] == 0 for d in s["days"])
    assert s["top_users"] == [] and s["regions"] == []
