from app.i18n import translate
from app.translit import to_cyrillic


def test_basic_rules():
    assert to_cyrillic("Bugun") == "Бугун"
    assert to_cyrillic("Ma'lumotlar noto'g'ri kiritilgan") == "Маълумотлар нотўғри киритилган"
    assert to_cyrillic("Yorug' mavzu") == "Ёруғ мавзу"
    assert to_cyrillic("yo'q, eslatma, poeziya, yer") == "йўқ, эслатма, поэзия, ер"
    assert to_cyrillic("Is'hoq") == "Исҳоқ"


def test_placeholders_and_exceptions():
    assert to_cyrillic("{name} vaqti kirdi") == "{name} вақти кирди"
    assert to_cyrillic("Motivatsiya, sentabrda, kompyuter") == "Мотивация, сентябрда, компьютер"
    assert to_cyrillic("Email: siz@example.com") == "Email: сиз@example.com"


def test_translate_kr():
    assert translate("Odat topilmadi", "kr") == "Одат топилмади"
    assert translate("Odat topilmadi", "uz") == "Odat topilmadi"


def test_api_accepts_cyrillic_header(client):
    r = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrongpass"},
                    headers={"Accept-Language": "uz-Cyrl"})
    assert r.status_code in (400, 401)
    assert r.json()["detail"] == "Email ёки парол нотўғри"
