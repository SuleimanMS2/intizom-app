import datetime as dt

from app.habit_stats import compute_stats
from tests.conftest import register

D = dt.date


# ---------- Streak mantiqi ----------


def test_streak_skips_unscheduled_days_and_unfinished_today():
    # Faqat dushanba(0), chorshanba(2), juma(4). 2026-11-16 — dushanba.
    weekdays = {0, 2, 4}
    start = D(2026, 11, 2)
    done = {D(2026, 11, 11), D(2026, 11, 13)}  # chorshanba, juma
    s = compute_stats(weekdays, start, done, today=D(2026, 11, 16))
    # Bugun (dushanba) hali bajarilmagan — seriya uzilmaydi
    assert s.current_streak == 2
    # 9-noyabr (dushanba) o'tkazib yuborilgan — avvalgi seriya yo'q
    assert s.best_streak == 2
    assert s.total_done == 2


def test_streak_breaks_on_missed_scheduled_day():
    s = compute_stats(set(range(7)), D(2026, 11, 1), {D(2026, 11, 10), D(2026, 11, 12)}, D(2026, 11, 12))
    assert s.current_streak == 1
    assert s.best_streak == 1


def test_rate_30_ignores_today_until_done():
    today = D(2026, 11, 16)
    s = compute_stats(set(range(7)), today - dt.timedelta(days=3), {today - dt.timedelta(days=1)}, today)
    # 3 ta o'tgan kun rejada, 1 tasi bajarilgan; bugun hisobga olinmaydi
    assert s.rate_30 == round(1 / 3, 3)


# ---------- Auth ----------


def test_register_login_me(client):
    headers = register(client)
    assert client.get("/api/auth/me", headers=headers).json()["email"] == "ali@example.com"

    dup = client.post("/api/auth/register", json={"name": "A", "email": "ALI@example.com", "password": "parol123"})
    assert dup.status_code == 409

    bad = client.post("/api/auth/login", json={"email": "ali@example.com", "password": "xato"})
    assert bad.status_code == 401

    ok = client.post("/api/auth/login", json={"email": "Ali@Example.com", "password": "parol123"})
    assert ok.status_code == 200

    upd = client.patch("/api/auth/me", headers=headers, json={"identity": "  Men sog'lom odamman  "})
    assert upd.json()["identity"] == "Men sog'lom odamman"


def test_requires_auth(client):
    assert client.get("/api/habits").status_code == 401
    assert client.get("/api/habits", headers={"Authorization": "Bearer yaroqsiz"}).status_code == 401


# ---------- Habits ----------


def test_habit_flow(client):
    h = register(client)
    today = "2026-11-16"
    r = client.post(
        "/api/habits",
        headers=h,
        json={"name": "  Kitob o'qish ", "icon": "📚", "days": [0, 2, 4, 2], "start_date": "2026-11-09"},
    )
    assert r.status_code == 201, r.text
    habit = r.json()
    assert habit["name"] == "Kitob o'qish"
    assert habit["days"] == [0, 2, 4]

    # Kecha (yakshanba) rejada yo'q, bugun (dushanba) bor
    lst = client.get("/api/habits", headers=h, params={"date": "2026-11-15", "today": today}).json()
    assert lst[0]["scheduled"] is False
    lst = client.get("/api/habits", headers=h, params={"date": today, "today": today}).json()
    assert lst[0]["scheduled"] is True and lst[0]["done"] is False

    for day in ("2026-11-11", "2026-11-13", today):
        r = client.put(f"/api/habits/{habit['id']}/logs/{day}", headers=h, params={"today": today})
        assert r.status_code == 200
    # Takroriy belgilash xavfsiz
    r = client.put(f"/api/habits/{habit['id']}/logs/{today}", headers=h, params={"today": today})
    out = r.json()
    assert out["done"] is True
    assert out["current_streak"] == 3
    assert out["total_done"] == 3

    r = client.delete(f"/api/habits/{habit['id']}/logs/{today}", headers=h, params={"today": today})
    assert r.json()["done"] is False and r.json()["current_streak"] == 2

    future = client.put(f"/api/habits/{habit['id']}/logs/2030-01-01", headers=h, params={"today": today})
    assert future.status_code == 400

    r = client.patch(f"/api/habits/{habit['id']}", headers=h, json={"archived": True})
    assert r.json()["archived"] is True
    assert client.get("/api/habits", headers=h).json() == []
    assert len(client.get("/api/habits", headers=h, params={"include_archived": True}).json()) == 1

    assert client.patch(f"/api/habits/{habit['id']}", headers=h, json={"days": []}).status_code == 422
    assert client.delete(f"/api/habits/{habit['id']}", headers=h).status_code == 204


def test_users_are_isolated(client):
    a = register(client, "a@example.com")
    b = register(client, "b@example.com")
    habit = client.post("/api/habits", headers=a, json={"name": "Suv"}).json()
    task = client.post("/api/tasks", headers=a, json={"title": "Ish", "date": "2026-11-16"}).json()
    assert client.patch(f"/api/habits/{habit['id']}", headers=b, json={"name": "X"}).status_code == 404
    assert client.put(f"/api/habits/{habit['id']}/logs/2026-11-16", headers=b).status_code == 404
    assert client.delete(f"/api/tasks/{task['id']}", headers=b).status_code == 404
    assert client.get("/api/tasks", headers=b, params={"date": "2026-11-16"}).json() == []


# ---------- Tasks ----------


def test_task_flow(client):
    h = register(client)
    day = "2026-11-16"
    t1 = client.post("/api/tasks", headers=h, json={"title": "Hisobot", "date": day, "time": "09:30", "important": True}).json()
    t2 = client.post("/api/tasks", headers=h, json={"title": "Sport", "date": day}).json()
    assert t2["sort_order"] == t1["sort_order"] + 1
    assert client.post("/api/tasks", headers=h, json={"title": "   ", "date": day}).status_code == 422
    assert client.post("/api/tasks", headers=h, json={"title": "X", "date": day, "time": "25:00"}).status_code == 422

    r = client.patch(f"/api/tasks/{t1['id']}", headers=h, json={"done": True, "time": None})
    assert r.json()["done"] is True and r.json()["time"] is None

    r = client.patch(f"/api/tasks/{t2['id']}", headers=h, json={"date": "2026-11-17"})
    assert r.json()["date"] == "2026-11-17"

    summary = client.get("/api/tasks/summary", headers=h, params={"start": "2026-11-16", "end": "2026-11-22"}).json()
    assert summary == [
        {"date": "2026-11-16", "total": 1, "done": 1},
        {"date": "2026-11-17", "total": 1, "done": 0},
    ]
    assert client.delete(f"/api/tasks/{t1['id']}", headers=h).status_code == 204
    assert client.get("/api/tasks", headers=h, params={"date": day}).json() == []


# ---------- Stats ----------


def test_stats(client):
    h = register(client)
    today = "2026-11-16"
    habit = client.post("/api/habits", headers=h, json={"name": "Suv", "start_date": "2026-11-14"}).json()
    client.post("/api/habits", headers=h, json={"name": "Sport", "days": [1], "start_date": "2026-11-14"})
    for day in ("2026-11-14", "2026-11-15", today):
        client.put(f"/api/habits/{habit['id']}/logs/{day}", headers=h, params={"today": today})
    client.post("/api/tasks", headers=h, json={"title": "A", "date": today})

    s = client.get("/api/stats", headers=h, params={"today": today, "days": 14}).json()
    assert s["habits_active"] == 2
    assert s["today_scheduled"] == 1 and s["today_done"] == 1
    assert s["best_streak"] == 3
    assert s["total_done"] == 3
    assert len(s["heatmap"]) == 14 and s["heatmap"][-1] == {"date": today, "scheduled": 1, "done": 1}
    assert s["weekdays"][0] == 1.0  # dushanba
    assert s["tasks_total_30"] == 1 and s["tasks_done_30"] == 0


# ---------- Namoz ----------


def test_prayer_profile_and_logs(client):
    h = register(client)
    me = client.get("/api/auth/me", headers=h).json()
    assert me["prayer_mode"] is False and me["region"] == "toshkent-sh"

    assert client.patch("/api/auth/me", headers=h, json={"region": "mars"}).status_code == 422
    me = client.patch("/api/auth/me", headers=h, json={"prayer_mode": True, "region": "andijon"}).json()
    assert me["prayer_mode"] is True and me["region"] == "andijon"
    # prayer_mode=false ham saqlanishi kerak
    assert client.patch("/api/auth/me", headers=h, json={"prayer_mode": False}).json()["prayer_mode"] is False

    regions = client.get("/api/prayer/regions", headers=h).json()
    assert len(regions) == 14
    assert {"key": "buxoro", "name": "Buxoro", "jamoat_months": ["2026-11"]} in regions

    day = client.get("/api/prayer/day", headers=h, params={"date": "2026-11-20"}).json()
    assert day["region"] == "andijon" and day["is_friday"] is True
    assert list(day["times"]) == ["fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"]
    assert day["done"] == []
    assert day["jamoat"] is None  # Andijon uchun jamoat jadvali yo'q

    bux = client.get("/api/prayer/day", headers=h, params={"date": "2026-11-18", "region": "buxoro"}).json()
    assert bux["jamoat"]["dhuhr"] == "13:10" and bux["times"]["dhuhr"] == "12:27"

    for p in ("isha", "fajr", "fajr"):
        assert client.put(f"/api/prayer/logs/2026-11-16/{p}", headers=h).status_code == 204
    assert client.put("/api/prayer/logs/2026-11-16/witr", headers=h).status_code == 404
    day = client.get("/api/prayer/day", headers=h, params={"date": "2026-11-16"}).json()
    assert day["done"] == ["fajr", "isha"]  # namoz tartibida

    assert client.delete("/api/prayer/logs/2026-11-16/isha", headers=h).status_code == 204
    s = client.get("/api/stats", headers=h, params={"today": "2026-11-16"}).json()
    assert s["prayers_done_7"] == 1


def test_habit_and_task_prayer_anchor(client):
    h = register(client)
    habit = client.post("/api/habits", headers=h, json={"name": "Qur'on", "time_of_day": "fajr", "days": [0, 2, 4]}).json()
    assert habit["time_of_day"] == "fajr" and habit["days"] == [0, 2, 4]

    t = client.post("/api/tasks", headers=h, json={"title": "Hisobot", "date": "2026-11-16", "slot": "dhuhr"}).json()
    assert t["slot"] == "dhuhr"
    assert client.post("/api/tasks", headers=h, json={"title": "X", "date": "2026-11-16", "slot": "tahajjud"}).status_code == 422
    t = client.patch(f"/api/tasks/{t['id']}", headers=h, json={"slot": None}).json()
    assert t["slot"] is None


# ---------- Tillar ----------


def test_error_messages_follow_accept_language(client):
    body = {"email": "x@example.com", "password": "notogri"}
    assert client.post("/api/auth/login", json=body).json()["detail"] == "Email yoki parol noto'g'ri"
    ru = client.post("/api/auth/login", json=body, headers={"Accept-Language": "ru"})
    assert ru.status_code == 401 and ru.json()["detail"] == "Неверный email или пароль"
    en = client.post("/api/auth/login", json=body, headers={"Accept-Language": "en-US,en;q=0.9"})
    assert en.json()["detail"] == "Incorrect email or password"
    # 401 sarlavhasi saqlanadi
    r = client.get("/api/habits", headers={"Accept-Language": "en"})
    assert r.status_code == 401 and r.headers.get("www-authenticate") == "Bearer"


def test_every_api_error_message_is_translated():
    import pathlib
    import re

    from app.i18n import MESSAGES

    src = pathlib.Path(__file__).resolve().parent.parent / "app"
    found = set()
    for f in src.rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        found |= set(re.findall(r'HTTPException\(\s*(?:status\.\w+|status_code=status\.\w+),\s*(?:detail=)?"([^"]+)"', text))
        found |= set(re.findall(r'detail="([^"]+)"', text))
    assert found, "xabarlar topilmadi"
    missing = [m for m in found if m not in MESSAGES or set(MESSAGES[m]) != {"ru", "en"}]
    assert not missing, missing


# ---------- Qoralama ----------


def test_notes_crud_search_and_filters(client):
    h = register(client)
    doc = '{"type":"doc","content":[]}'
    shop = client.post("/api/notes", headers=h, json={
        "title": "Bozor ro'yxati", "content": doc, "content_text": "Non\nSut\nTuxum",
        "color": "sky", "checks_total": 3, "checks_done": 1,
    })
    assert shop.status_code == 201, shop.text
    shop = shop.json()
    med = client.post("/api/notes", headers=h, json={"title": "Dorilar", "content_text": "Vitamin D 100% kuniga", "color": "rose"}).json()
    idea = client.post("/api/notes", headers=h, json={"title": "Loyiha g'oyasi", "content_text": "Ilova uchun reja"}).json()

    titles = lambda r: [n["title"] for n in r.json()]  # noqa: E731
    # Eng oxirgi o'zgargani birinchi
    assert titles(client.get("/api/notes", headers=h)) == ["Loyiha g'oyasi", "Dorilar", "Bozor ro'yxati"]

    # Qidiruv: sarlavha va matnda, katta-kichik harf farqsiz, bir necha so'z
    assert titles(client.get("/api/notes", headers=h, params={"q": "SUT"})) == ["Bozor ro'yxati"]
    assert titles(client.get("/api/notes", headers=h, params={"q": "ilova reja"})) == ["Loyiha g'oyasi"]
    # % va _ belgilar maxsus emas
    assert titles(client.get("/api/notes", headers=h, params={"q": "100%"})) == ["Dorilar"]
    assert titles(client.get("/api/notes", headers=h, params={"q": "%"})) == ["Dorilar"]

    assert titles(client.get("/api/notes", headers=h, params={"color": "rose"})) == ["Dorilar"]
    assert titles(client.get("/api/notes", headers=h, params={"checklist": True})) == ["Bozor ro'yxati"]
    assert client.get("/api/notes", headers=h, params={"color": "black"}).status_code == 422

    # Qadash tartibni o'zgartiradi, lekin "o'zgartirilgan vaqt"ni emas
    before = client.get(f"/api/notes/{shop['id']}", headers=h).json()["updated_at"]
    r = client.patch(f"/api/notes/{shop['id']}", headers=h, json={"pinned": True})
    assert r.json()["pinned"] is True and r.json()["updated_at"] == before
    assert titles(client.get("/api/notes", headers=h))[0] == "Bozor ro'yxati"

    # Tahrirlash
    r = client.patch(f"/api/notes/{med['id']}", headers=h, json={"title": "Dorilar 💊", "font": "serif", "font_size": "lg"})
    assert r.json()["title"] == "Dorilar 💊" and r.json()["font"] == "serif"
    assert client.patch(f"/api/notes/{med['id']}", headers=h, json={"font": "comic"}).status_code == 422

    # Arxiv
    client.patch(f"/api/notes/{idea['id']}", headers=h, json={"archived": True})
    assert "Loyiha g'oyasi" not in titles(client.get("/api/notes", headers=h))
    assert titles(client.get("/api/notes", headers=h, params={"archived": True})) == ["Loyiha g'oyasi"]

    # Ko'rinish (preview) qisqartiriladi
    long = client.post("/api/notes", headers=h, json={"title": "Uzun", "content_text": "a" * 1000}).json()
    item = next(n for n in client.get("/api/notes", headers=h).json() if n["id"] == long["id"])
    assert len(item["preview"]) <= 281 and "content" not in item

    assert client.delete(f"/api/notes/{long['id']}", headers=h).status_code == 204
    assert client.get(f"/api/notes/{long['id']}", headers=h).status_code == 404


def test_notes_are_private(client):
    a = register(client, "a@example.com")
    b = register(client, "b@example.com")
    note = client.post("/api/notes", headers=a, json={"title": "Maxfiy"}).json()
    assert client.get(f"/api/notes/{note['id']}", headers=b).status_code == 404
    assert client.patch(f"/api/notes/{note['id']}", headers=b, json={"title": "x"}).status_code == 404
    assert client.delete(f"/api/notes/{note['id']}", headers=b).status_code == 404
    assert client.get("/api/notes", headers=b).json() == []
    r = client.get(f"/api/notes/{note['id']}", headers={**b, "Accept-Language": "en"})
    assert r.json()["detail"] == "Note not found"


def test_timestamps_are_timezone_aware(client):
    h = register(client)
    note = client.post("/api/notes", headers=h, json={"title": "Vaqt"}).json()
    task = client.post("/api/tasks", headers=h, json={"title": "Vaqt", "date": "2026-11-18"}).json()
    me = client.get("/api/auth/me", headers=h).json()
    for value in (note["created_at"], note["updated_at"], task["created_at"], me["created_at"]):
        assert value.endswith("Z") or value.endswith("+00:00"), value


# ---------- Eslatmalar (lokal bildirishnomalar uchun) ----------


def test_reminders_feed(client):
    h = register(client)
    # 2026-11-16 — dushanba
    daily = client.post("/api/habits", headers=h, json={"name": "Suv", "start_date": "2026-11-16"}).json()
    client.post("/api/habits", headers=h, json={"name": "Sport", "days": [1], "start_date": "2026-11-16"})
    archived = client.post("/api/habits", headers=h, json={"name": "Eski", "start_date": "2026-11-16"}).json()
    client.patch(f"/api/habits/{archived['id']}", headers=h, json={"archived": True})
    client.put(f"/api/habits/{daily['id']}/logs/2026-11-16", headers=h, params={"today": "2026-11-16"})
    client.post("/api/tasks", headers=h, json={"title": "Hisobot", "date": "2026-11-16", "time": "09:30"})
    done_task = client.post("/api/tasks", headers=h, json={"title": "Tayyor", "date": "2026-11-16"}).json()
    client.patch(f"/api/tasks/{done_task['id']}", headers=h, json={"done": True})
    client.post("/api/tasks", headers=h, json={"title": "Bozor", "date": "2026-11-17", "slot": "asr"})

    # Eslatmalar standart holatda o'chiq (premium uchun) — bo'sh ro'yxat
    assert client.get("/api/reminders", headers=h, params={"start": "2026-11-16", "days": 3}).json() == []
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")
    client.put("/api/admin/settings", headers=admin, json={"features": {"notifications": True}})

    days = client.get("/api/reminders", headers=h, params={"start": "2026-11-16", "days": 3}).json()
    assert [d["date"] for d in days] == ["2026-11-16", "2026-11-17", "2026-11-18"]
    mon, tue, _ = days
    # Bajarilgan "Suv" dushanbada yo'q; "Sport" faqat seshanba; arxivdagisi hech qachon
    assert [x["name"] for x in mon["habits"]] == []
    assert [x["name"] for x in tue["habits"]] == ["Suv", "Sport"]
    assert [t["title"] for t in mon["tasks"]] == ["Hisobot"]
    assert tue["tasks"] == [{"id": tue["tasks"][0]["id"], "title": "Bozor", "time": None, "slot": "asr"}]
    # Namoz rejimi o'chiq — vaqtlar yo'q
    assert mon["prayer"] is None

    client.patch("/api/auth/me", headers=h, json={"prayer_mode": True, "region": "buxoro"})
    days = client.get("/api/reminders", headers=h, params={"start": "2026-11-20", "days": 1}).json()
    assert days[0]["is_friday"] is True
    assert days[0]["prayer"]["jamoat"]["dhuhr"] == "13:10"
    assert client.get("/api/reminders", headers=h, params={"days": 30}).status_code == 422


# ---------- Fikr-mulohaza va admin panel ----------


def _make_admin(email: str):
    from app.cli import set_admin

    assert set_admin(email, True) == 0


def test_feedback_only_visible_to_admin(client):
    user = register(client, "user@example.com")
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")

    r = client.post("/api/feedback", headers=user, json={"kind": "bug", "message": "  Tugma ishlamayapti  ", "rating": 4, "platform": "android"})
    assert r.status_code == 201 and r.json() == {"ok": True}
    assert client.post("/api/feedback", headers=user, json={"message": "  "}).status_code == 422
    assert client.post("/api/feedback", headers=user, json={"message": "ok ok", "rating": 9}).status_code == 422

    # Oddiy foydalanuvchi admin API'ga kira olmaydi
    for path in ("/api/admin/feedback", "/api/admin/users", "/api/admin/stats", "/api/admin/settings"):
        assert client.get(path, headers=user).status_code == 403
    assert client.get("/api/admin/stats").status_code == 401

    items = client.get("/api/admin/feedback", headers=admin).json()
    assert len(items) == 1
    fb = items[0]
    assert fb["message"] == "Tugma ishlamayapti" and fb["user_email"] == "user@example.com" and fb["status"] == "new"

    r = client.patch(f"/api/admin/feedback/{fb['id']}", headers=admin, json={"status": "done", "admin_note": "Tuzatildi"})
    assert r.json()["status"] == "done" and r.json()["admin_note"] == "Tuzatildi"
    assert client.get("/api/admin/feedback", headers=admin, params={"status": "new"}).json() == []
    assert client.delete(f"/api/admin/feedback/{fb['id']}", headers=admin).status_code == 204


def test_feedback_daily_limit(client):
    h = register(client)
    for _ in range(10):
        assert client.post("/api/feedback", headers=h, json={"message": "taklif"}).status_code == 201
    r = client.post("/api/feedback", headers=h, json={"message": "yana"}, )
    assert r.status_code == 429


def test_admin_users_block_and_delete(client):
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")
    victim = register(client, "ali@example.com")
    client.post("/api/habits", headers=victim, json={"name": "Suv"})
    client.post("/api/feedback", headers=victim, json={"message": "Zo'r ilova"})

    me = client.get("/api/auth/me", headers=admin).json()
    assert me["is_admin"] is True

    page = client.get("/api/admin/users", headers=admin, params={"q": "ALI@EXAMPLE"}).json()
    assert page["total"] == 1 and page["items"][0]["habits"] == 1
    vid = page["items"][0]["id"]

    stats = client.get("/api/admin/stats", headers=admin).json()
    assert stats["users_total"] == 2 and stats["feedback_new"] == 1 and stats["active_today"] == 2

    # Bloklash: mavjud sessiya ham, kirish ham ishlamaydi
    assert client.patch(f"/api/admin/users/{vid}", headers=admin, json={"is_active": False}).status_code == 204
    assert client.get("/api/habits", headers=victim).status_code == 401
    r = client.post("/api/auth/login", json={"email": "ali@example.com", "password": "parol123"})
    assert r.status_code == 403
    assert client.post("/api/auth/login", json={"email": "ali@example.com", "password": "parol123"}, headers={"Accept-Language": "en"}).json()["detail"] == "Your account is blocked. Please contact the administrator."
    client.patch(f"/api/admin/users/{vid}", headers=admin, json={"is_active": True})
    assert client.get("/api/habits", headers=victim).status_code == 200

    # O'zini yoki boshqa adminni o'zgartirib bo'lmaydi
    assert client.patch(f"/api/admin/users/{me['id']}", headers=admin, json={"is_active": False}).status_code == 400
    assert client.delete(f"/api/admin/users/{me['id']}", headers=admin).status_code == 400

    # O'chirish: ma'lumotlar ketadi, taklif qoladi (muallifsiz)
    assert client.delete(f"/api/admin/users/{vid}", headers=admin).status_code == 204
    assert client.get("/api/admin/users", headers=admin).json()["total"] == 1
    fb = client.get("/api/admin/feedback", headers=admin).json()
    assert len(fb) == 1 and fb[0]["user_id"] is None


def test_admin_settings_and_public_config(client):
    admin = register(client, "boss@example.com")
    _make_admin("boss@example.com")

    cfg = client.get("/api/config").json()  # kirishsiz ham ochiq
    assert cfg["features"] == {"notes": True, "prayer": True, "stats": True, "timer": True, "finance": True, "notifications": False}
    assert cfg["announcement"]["active"] is False and cfg["announcement"]["version"] == 0

    new = {
        "features": {"notes": False, "prayer": True, "stats": True},
        "announcement": {"active": True, "tone": "warning", "text": {"uz": "Texnik ishlar", "ru": "Тех. работы", "en": "Maintenance"}},
    }
    saved = client.put("/api/admin/settings", headers=admin, json=new).json()
    assert saved["announcement"]["version"] == 1
    cfg = client.get("/api/config").json()
    assert cfg["features"]["notes"] is False and cfg["announcement"]["text"]["uz"] == "Texnik ishlar"

    # O'zgarmasa versiya oshmaydi; matn o'zgarsa oshadi
    assert client.put("/api/admin/settings", headers=admin, json=new).json()["announcement"]["version"] == 1
    new["announcement"]["text"]["uz"] = "Yangi versiya"
    assert client.put("/api/admin/settings", headers=admin, json=new).json()["announcement"]["version"] == 2
    assert client.put("/api/admin/settings", headers=admin, json={"announcement": {"tone": "red"}}).status_code == 422


def test_cli_make_admin_unknown_email():
    from app.cli import main

    assert main(["make-admin", "nobody@example.com"]) == 1
    assert main([]) == 2


# ---------- Hisob xavfsizligi va yagona admin ----------


def test_change_password_and_email(client):
    h = register(client, "ali@example.com")
    bad = client.post("/api/auth/password", headers=h, json={"current_password": "xato", "new_password": "yangiparol1"})
    assert bad.status_code == 400
    assert client.post("/api/auth/password", headers=h, json={"current_password": "parol123", "new_password": "qisqa"}).status_code == 422
    assert client.post("/api/auth/password", headers=h, json={"current_password": "parol123", "new_password": "yangiparol1"}).status_code == 204
    assert client.post("/api/auth/login", json={"email": "ali@example.com", "password": "parol123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "ali@example.com", "password": "yangiparol1"}).status_code == 200

    register(client, "band@example.com")
    r = client.post("/api/auth/email", headers=h, json={"current_password": "yangiparol1", "email": "band@example.com"})
    assert r.status_code == 409
    r = client.post("/api/auth/email", headers=h, json={"current_password": "yangiparol1", "email": "Yangi@Example.com"})
    assert r.status_code == 200 and r.json()["email"] == "yangi@example.com"
    assert client.post("/api/auth/login", json={"email": "yangi@example.com", "password": "yangiparol1"}).status_code == 200


def test_only_one_admin(client, tmp_path, monkeypatch):
    import pytest
    from sqlalchemy.exc import IntegrityError

    from app import cli
    from app.database import SessionLocal
    from app.models import User

    monkeypatch.setattr(cli, "CREDENTIALS_FILE", tmp_path / "admin.txt")
    assert cli.create_admin("Admin@Intizom.uz") == 0
    saved = (tmp_path / "admin.txt").read_text(encoding="utf-8")
    password = saved.split("Parol:")[1].split()[0]
    assert len(password) == 16

    # Yaratilgan login/parol bilan kirish va admin API
    login = client.post("/api/auth/login", json={"email": "admin@intizom.uz", "password": password}).json()
    assert login["user"]["is_admin"] is True
    admin = {"Authorization": f"Bearer {login['access_token']}"}
    assert client.get("/api/admin/stats", headers=admin).status_code == 200

    # Ikkinchi admin — CLI orqali ham, bazaga to'g'ridan-to'g'ri ham bo'lmaydi
    register(client, "boshqa@example.com")
    assert cli.create_admin("boshqa@example.com") == 1
    assert cli.set_admin("boshqa@example.com", True) == 1
    with SessionLocal() as db:
        db.scalar(__import__("sqlalchemy").select(User).where(User.email == "boshqa@example.com")).is_admin = True
        with pytest.raises(IntegrityError):
            db.commit()

    # Admin login va parolini o'zgartirsa ham admin bo'lib qoladi
    r = client.post("/api/auth/email", headers=admin, json={"current_password": password, "email": "men@intizom.uz"})
    assert r.json()["is_admin"] is True
    assert cli.reset_admin_password() == 0
    new_pw = (tmp_path / "admin.txt").read_text(encoding="utf-8").split("Parol:")[1].split()[0]
    assert new_pw != password
    assert client.post("/api/auth/login", json={"email": "men@intizom.uz", "password": new_pw}).json()["user"]["is_admin"] is True


def test_habit_range_logs(client):
    h = register(client)
    hid = client.post("/api/habits", headers=h, json={"name": "Kitob", "days": [0, 1, 2, 3, 4, 5, 6]}).json()["id"]
    today = dt.date.today()
    for d in (today, today - dt.timedelta(days=1), today - dt.timedelta(days=40)):
        assert client.put(f"/api/habits/{hid}/logs/{d}", headers=h).status_code == 200
    start = today - dt.timedelta(days=30)
    r = client.get("/api/habits/logs", headers=h, params={"start": str(start), "end": str(today)})
    assert r.status_code == 200
    assert r.json() == [{"habit_id": hid, "dates": [str(today - dt.timedelta(days=1)), str(today)]}]
    # Boshqa foydalanuvchi ko'rmaydi; oraliq cheklangan
    h2 = register(client, "vali@example.com")
    assert client.get("/api/habits/logs", headers=h2, params={"start": str(start), "end": str(today)}).json() == []
    assert client.get("/api/habits/logs", headers=h, params={"start": "2026-01-01", "end": "2026-05-01"}).status_code == 400


def test_menu_sections_off_by_default_and_toggle(client):
    h = register(client)
    me = client.get("/api/auth/me", headers=h).json()
    assert me["show_stats"] is False and me["show_finance"] is False

    r = client.patch("/api/auth/me", headers=h, json={"show_finance": True})
    assert r.status_code == 200
    assert r.json()["show_finance"] is True and r.json()["show_stats"] is False

    r = client.patch("/api/auth/me", headers=h, json={"show_stats": True, "show_finance": False})
    assert r.json()["show_stats"] is True and r.json()["show_finance"] is False
