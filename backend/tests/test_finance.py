from tests.conftest import register


def _cats(client, h):
    r = client.get("/api/finance/categories", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _add(client, h, **body):
    r = client.post("/api/finance/entries", headers=h, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_default_categories_seeded_once(client):
    h = register(client)
    first = _cats(client, h)
    keys = {(c["kind"], c["key"]) for c in first}
    assert ("expense", "car") in keys and ("expense", "home") in keys and ("income", "salary") in keys
    assert len(_cats(client, h)) == len(first)  # qayta chaqirilganda ko'paymaydi


def test_entries_and_summary(client):
    h = register(client)
    cats = _cats(client, h)
    car = next(c for c in cats if c["key"] == "car")
    home = next(c for c in cats if c["key"] == "home")
    salary = next(c for c in cats if c["key"] == "salary")

    _add(client, h, kind="expense", amount=150_000, category_id=car["id"], date="2026-11-25", note=" Benzin ")
    _add(client, h, kind="expense", amount=50_000, category_id=car["id"], date="2026-11-26")
    _add(client, h, kind="expense", amount=300_000, category_id=home["id"], date="2026-11-26")
    _add(client, h, kind="income", amount=5_000_000, category_id=salary["id"], date="2026-11-24")
    _add(client, h, kind="expense", amount=99_000, category_id=home["id"], date="2026-11-10")  # o'tgan hafta

    entries = client.get("/api/finance/entries", headers=h, params={"start": "2026-11-23", "end": "2026-11-29"}).json()
    assert [e["date"] for e in entries] == ["2026-11-26", "2026-11-26", "2026-11-25", "2026-11-24"]
    assert entries[2]["note"] == "Benzin"

    s = client.get("/api/finance/summary", headers=h, params={"start": "2026-11-23", "end": "2026-11-29"}).json()
    assert s["income"] == 5_000_000
    assert s["expense"] == 500_000
    assert s["balance"] == 4_500_000
    assert s["count"] == 4
    assert len(s["days"]) == 7
    assert s["days"][3] == {"date": "2026-11-26", "income": 0, "expense": 350_000}
    exp = [c for c in s["by_category"] if c["kind"] == "expense"]
    assert exp[0] == {"category_id": home["id"], "kind": "expense", "total": 300_000, "count": 1}
    assert exp[1]["total"] == 200_000 and exp[1]["count"] == 2
    # Oldingi hafta (16–22 noyabr) — 10-noyabr kirmaydi
    assert s["prev_expense"] == 0

    month = client.get("/api/finance/summary", headers=h, params={"start": "2026-11-01", "end": "2026-11-30"}).json()
    assert month["expense"] == 599_000


def test_validation_and_ownership(client):
    h = register(client)
    cats = _cats(client, h)
    salary = next(c for c in cats if c["key"] == "salary")
    car = next(c for c in cats if c["key"] == "car")

    # Daromad kategoriyasi xarajatga to'g'ri kelmaydi
    bad = client.post(
        "/api/finance/entries", headers=h, json={"kind": "expense", "amount": 1000, "category_id": salary["id"], "date": "2026-11-26"}
    )
    assert bad.status_code == 422
    assert client.post("/api/finance/entries", headers=h, json={"kind": "expense", "amount": 0, "date": "2026-11-26"}).status_code == 422
    assert (
        client.get("/api/finance/summary", headers=h, params={"start": "2026-11-30", "end": "2026-11-01"}).status_code == 422
    )
    assert (
        client.get("/api/finance/entries", headers=h, params={"start": "2025-01-01", "end": "2026-11-01"}).status_code == 422
    )

    e = _add(client, h, kind="expense", amount=20_000, category_id=car["id"], date="2026-11-26")

    other = register(client, "vali@example.com")
    assert client.delete(f"/api/finance/entries/{e['id']}", headers=other).status_code == 404
    assert client.patch(f"/api/finance/categories/{car['id']}", headers=other, json={"name": "X"}).status_code == 404
    stolen = client.post(
        "/api/finance/entries", headers=other, json={"kind": "expense", "amount": 1, "category_id": car["id"], "date": "2026-11-26"}
    )
    assert stolen.status_code == 404


def test_update_entry_and_categories(client):
    h = register(client)
    cats = _cats(client, h)
    car = next(c for c in cats if c["key"] == "car")
    e = _add(client, h, kind="expense", amount=20_000, category_id=car["id"], date="2026-11-26")

    r = client.patch(f"/api/finance/entries/{e['id']}", headers=h, json={"amount": 25_000, "note": "Yuvish"})
    assert r.json()["amount"] == 25_000 and r.json()["note"] == "Yuvish" and r.json()["category_id"] == car["id"]

    # Tur o'zgarsa, mos kelmaydigan kategoriya olib tashlanadi
    r = client.patch(f"/api/finance/entries/{e['id']}", headers=h, json={"kind": "income"})
    assert r.json()["kind"] == "income" and r.json()["category_id"] is None

    # O'z kategoriyasi
    c = client.post("/api/finance/categories", headers=h, json={"kind": "expense", "name": " Sport ", "icon": "🏋️", "color": "teal"})
    assert c.status_code == 201
    assert c.json()["name"] == "Sport" and c.json()["key"] is None
    r = client.patch(f"/api/finance/categories/{c.json()['id']}", headers=h, json={"name": "Fitnes"})
    assert r.json()["name"] == "Fitnes"
    assert client.post("/api/finance/categories", headers=h, json={"kind": "expense", "name": "  "}).status_code == 422

    # O'chirish — arxivlash, yozuvlar kategoriyasini yo'qotmaydi
    used = _add(client, h, kind="expense", amount=70_000, category_id=c.json()["id"], date="2026-11-26")
    assert client.delete(f"/api/finance/categories/{c.json()['id']}", headers=h).status_code == 204
    after = {x["id"]: x for x in _cats(client, h)}
    assert after[c.json()["id"]]["archived"] is True
    entries = client.get("/api/finance/entries", headers=h, params={"start": "2026-11-26", "end": "2026-11-26"}).json()
    assert next(x for x in entries if x["id"] == used["id"])["category_id"] == c.json()["id"]

    assert client.delete(f"/api/finance/entries/{used['id']}", headers=h).status_code == 204
