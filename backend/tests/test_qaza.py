import datetime as dt

from app.routers.qaza import qaza_days
from app.schemas import QazaPlanIn

from conftest import register


def test_qaza_days_calculation():
    today = dt.date(2026, 11, 25)
    # 2010-01-01 .. 2012-01-01 = 730 kun
    p = QazaPlanIn(puberty_year=2010, puberty_month=1, regular_year=2012, regular_month=1)
    assert qaza_days(p, today) == 730
    # Oy noma'lum: ehtiyot uchun balog'at yil boshidan, muntazam o'qish yil oxiridan
    assert qaza_days(QazaPlanIn(puberty_year=2010, regular_year=2011), today) == 730
    # Hayz: oyiga 7 kun (24 oy * 7 = 168), nifos 40
    p2 = QazaPlanIn(puberty_year=2010, puberty_month=1, regular_year=2012, regular_month=1, haid_days=7, nifas_days=40)
    assert qaza_days(p2, today) == 730 - 168 - 40
    # Muntazam o'qish shu yil bo'lsa, oy noma'lum — bugungacha
    assert qaza_days(QazaPlanIn(puberty_year=2026, puberty_month=1, regular_year=2026), today) == (today - dt.date(2026, 1, 1)).days


def test_qaza_flow(client):
    h = register(client)
    r = client.get("/api/qaza", headers=h)
    assert r.status_code == 200
    assert r.json()["plan"] is None

    # Belgilashdan oldin hisob kerak
    assert client.post("/api/qaza/fajr/adjust", headers=h, json={"kind": "done", "delta": 1}).status_code == 400

    body = {"puberty_year": 2010, "puberty_month": 1, "regular_year": 2011, "regular_month": 1}
    r = client.put("/api/qaza/plan", headers=h, json=body)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["days"] == 365
    assert [i["prayer"] for i in data["items"]] == ["fajr", "dhuhr", "asr", "maghrib", "isha", "witr"]
    assert all(i["remaining"] == 365 for i in data["items"])

    # O'qildi: −1; qo'shildi: +1; bekor qilish: manfiy delta
    r = client.post("/api/qaza/fajr/adjust", headers=h, json={"kind": "done", "delta": 1})
    fajr = r.json()["items"][0]
    assert (fajr["total"], fajr["done"], fajr["remaining"]) == (365, 1, 364)
    assert r.json()["today_done"] == 1 and r.json()["week_done"] == 1
    r = client.post("/api/qaza/asr/adjust", headers=h, json={"kind": "added", "delta": 2})
    assert r.json()["items"][2]["remaining"] == 367
    r = client.post("/api/qaza/fajr/adjust", headers=h, json={"kind": "done", "delta": -1})
    assert r.json()["items"][0]["remaining"] == 365
    assert r.json()["today_done"] == 0

    # Qayta hisoblash: o'qilganlar saqlanadi
    client.post("/api/qaza/dhuhr/adjust", headers=h, json={"kind": "done", "delta": 5})
    r = client.put("/api/qaza/plan", headers=h, json={**body, "regular_year": 2012, "include_witr": False})
    items = {i["prayer"]: i for i in r.json()["items"]}
    assert "witr" not in items
    assert items["dhuhr"]["remaining"] == 730 - 5
    assert items["asr"]["remaining"] == 732

    # Qo'lda kiritish: qolgan son aynan kiritilgani
    r = client.put("/api/qaza/plan", headers=h, json={"mode": "manual", "counts": {"fajr": 10, "dhuhr": 3}})
    items = {i["prayer"]: i for i in r.json()["items"]}
    assert items["fajr"]["remaining"] == 10 and items["dhuhr"]["remaining"] == 3 and items["isha"]["remaining"] == 0

    # Chegaralar
    assert client.post("/api/qaza/isha/adjust", headers=h, json={"kind": "done", "delta": 1}).status_code == 400
    assert client.post("/api/qaza/fajr/adjust", headers=h, json={"kind": "added", "delta": -1}).status_code == 400
    assert client.post("/api/qaza/sunnat/adjust", headers=h, json={"kind": "done", "delta": 1}).status_code == 404

    # Boshqa foydalanuvchi ko'rmaydi
    h2 = register(client, "vali@example.com")
    assert client.get("/api/qaza", headers=h2).json()["plan"] is None

    assert client.delete("/api/qaza", headers=h).status_code == 204
    assert client.get("/api/qaza", headers=h).json()["plan"] is None


def test_qaza_plan_validation(client):
    h = register(client)
    future = dt.date.today().year + 1
    cases = [
        {},
        {"puberty_year": 2012, "regular_year": future},
        {"puberty_year": 2015, "puberty_month": 6, "regular_year": 2014, "regular_month": 1},
        {"puberty_year": 2010, "regular_year": 2012, "haid_days": 20},
    ]
    for body in cases:
        r = client.put("/api/qaza/plan", headers=h, json=body)
        assert r.status_code == 422, (body, r.text)
