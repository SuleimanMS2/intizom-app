import pytest
from email_validator import EmailUndeliverableError

from app import email_check
from app.email_check import check_signup_email, suggest_domain


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        ("gmial.com", "gmail.com"),
        ("gmai.com", "gmail.com"),
        ("gmaill.com", "gmail.com"),
        ("gnail.com", "gmail.com"),
        ("gmail.co", "gmail.com"),
        ("gmail.con", "gmail.com"),
        ("gmail.ru", "gmail.com"),
        ("mail.ry", "mail.ru"),
        ("yandex.ry", "yandex.ru"),
        ("outlok.com", "outlook.com"),
        ("icloud.co", "icloud.com"),
    ],
)
def test_typo_domains_are_caught(domain, expected):
    assert suggest_domain(domain) == expected


@pytest.mark.parametrize("domain", ["gmail.com", "mail.ru", "bk.ru", "example.com", "intizom.uz", "gm.uz"])
def test_real_domains_pass(domain):
    assert suggest_domain(domain) is None


@pytest.mark.parametrize("email", ["ali.valiyev@gmail.com", "alivaliyev+intizom@gmail.com", "ali1990@gmail.com"])
def test_valid_gmail(email):
    assert check_signup_email(email, dns=False) is None


@pytest.mark.parametrize("email", ["ali@gmail.com", "ali_vali@gmail.com", ".alivali@gmail.com", "ali..vali@gmail.com"])
def test_invalid_gmail(email):
    assert check_signup_email(email, dns=False)


def test_dns_undeliverable(monkeypatch):
    def fake(*_a, **_k):
        raise EmailUndeliverableError("no")

    monkeypatch.setattr(email_check, "validate_email", fake)
    assert check_signup_email("ali@yoq-domen-12345.uz") == "Bunday email domeni mavjud emas yoki xat qabul qilmaydi"
    # Mashhur domenlar uchun DNS so'rovi yuborilmaydi
    assert check_signup_email("alivali@gmail.com") is None


def test_register_rejects_typo(client):
    r = client.post("/api/auth/register", json={"name": "Ali", "email": "alivali@gmial.com", "password": "parol123"})
    assert r.status_code == 422
    assert "domen" in r.json()["detail"]

    r = client.post(
        "/api/auth/register",
        json={"name": "Ali", "email": "alivali@gmail.co", "password": "parol123"},
        headers={"Accept-Language": "en"},
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "There's a typo in the email: the domain looks misspelled"

    r = client.post("/api/auth/register", json={"name": "Ali", "email": "alivali@gmail.com", "password": "parol123"})
    assert r.status_code == 201
