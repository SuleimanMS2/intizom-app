from tests.conftest import register


def test_focus_sessions_and_stats(client):
    h = register(client)
    habit = client.post("/api/habits", headers=h, json={"name": "Kitob", "start_date": "2026-11-16"}).json()

    def add(date: str, minutes: int = 25, **extra):
        r = client.post(
            "/api/focus/sessions",
            headers=h,
            json={"date": date, "started_at": f"{date}T09:00:00+05:00", "minutes": minutes, **extra},
        )
        assert r.status_code == 201, r.text
        return r.json()

    s = add("2026-11-26", habit_id=habit["id"])  # payshanba
    assert s["label"] == "Kitob"
    add("2026-11-26", 50)
    add("2026-11-23")  # dushanba — shu hafta
    add("2026-11-02")  # shu oy, o'tgan hafta
    add("2026-10-31")  # o'tgan oy

    st = client.get("/api/focus/stats", headers=h, params={"today": "2026-11-26"}).json()
    assert st["today"] == {"count": 2, "minutes": 75}
    assert st["week"] == {"count": 3, "minutes": 100}
    assert st["month"] == {"count": 4, "minutes": 125}
    assert st["avg_daily"] == round(4 / 26, 1)
    assert [d["count"] for d in st["week_days"]] == [1, 0, 0, 2, 0, 0, 0]
    assert st["week_days"][0]["date"] == "2026-11-23"
    assert len(st["recent"]) == 5

    # Boshqa foydalanuvchining odati va sessiyasi
    other = register(client, "vali@example.com")
    bad = client.post(
        "/api/focus/sessions",
        headers=other,
        json={"date": "2026-11-26", "started_at": "2026-11-26T09:00:00Z", "minutes": 25, "habit_id": habit["id"]},
    )
    assert bad.status_code == 404
    assert client.delete(f"/api/focus/sessions/{s['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/focus/sessions/{s['id']}", headers=h).status_code == 204
    st = client.get("/api/focus/stats", headers=h, params={"today": "2026-11-26"}).json()
    assert st["today"] == {"count": 1, "minutes": 50}

    # Noto'g'ri davomiylik
    r = client.post(
        "/api/focus/sessions", headers=h, json={"date": "2026-11-26", "started_at": "2026-11-26T09:00:00Z", "minutes": 0}
    )
    assert r.status_code == 422
