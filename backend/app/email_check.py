"""Email manzilini ro'yxatdan o'tishda chuqurroq tekshirish.

EmailStr faqat sintaksisni tekshiradi: "ali@gmial.com" yoki "ali@gmail.co" ham o'tib ketadi,
keyin foydalanuvchi o'z hisobiga kira olmay qoladi. Bu yerda:
  1) mashhur domenlardagi imlo xatolari (gmial.com, gmail.con, ...) ushlanadi;
  2) gmail.com manzillari Gmail qoidalari bo'yicha tekshiriladi;
  3) domen haqiqatan xat qabul qiladimi (DNS: MX/A yozuvlari) tekshiriladi.
"""

import re

from email_validator import EmailNotValidError, EmailUndeliverableError, validate_email

# Bu domenlar to'g'ri deb hisoblanadi; ularga juda o'xshash (lekin boshqa) domen — imlo xatosi
KNOWN_DOMAINS = (
    "gmail.com",
    "googlemail.com",
    "mail.ru",
    "inbox.ru",
    "list.ru",
    "bk.ru",
    "yandex.ru",
    "yandex.com",
    "ya.ru",
    "rambler.ru",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "me.com",
    "proton.me",
    "protonmail.com",
    "umail.uz",
)

# Mashhur xizmatlar nomi + noto'g'ri yozilgan zona: gmail.co, gmail.cm, gmail.ru ...
_PROVIDER_ZONE = {"gmail": "gmail.com", "googlemail": "googlemail.com", "yahoo": "yahoo.com",
                  "outlook": "outlook.com", "hotmail": "hotmail.com", "icloud": "icloud.com"}

_GMAIL_LOCAL = re.compile(r"^[a-z0-9](?:[a-z0-9.]*[a-z0-9])?$")


def _distance(a: str, b: str) -> int:
    """Damerau–Levenshtein masofasi (yonma-yon harflar almashuvi bitta xato hisoblanadi)."""
    prev2: list[int] = []
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = ca != cb
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[-1]


def suggest_domain(domain: str) -> str | None:
    """Domen mashhur domenning imlo xatosiga o'xshasa — to'g'risini qaytaradi."""
    domain = domain.lower()
    if domain in KNOWN_DOMAINS:
        return None
    name = domain.split(".", 1)[0]
    if name in _PROVIDER_ZONE and domain != _PROVIDER_ZONE[name]:
        return _PROVIDER_ZONE[name]
    best, best_d = None, 3
    for known in KNOWN_DOMAINS:
        d = _distance(domain, known)
        # qisqa domenlarda (mail.ru, bk.ru) 2 ta farq — bu boshqa domen bo'lishi mumkin
        limit = 1 if len(known) <= 7 else 2
        if d <= limit and d < best_d:
            best, best_d = known, d
    return best


def check_signup_email(email: str, *, dns: bool = True) -> str | None:
    """Xato bo'lsa, foydalanuvchiga ko'rsatiladigan (o'zbekcha) xabarni qaytaradi; aks holda None."""
    local, _, domain = email.lower().rpartition("@")
    if suggest_domain(domain):
        return "Email manzilida xato bor: domen noto'g'ri yozilganga o'xshaydi"
    if domain in ("gmail.com", "googlemail.com"):
        name = local.split("+", 1)[0]
        if not _GMAIL_LOCAL.fullmatch(name) or ".." in name or not 6 <= len(name.replace(".", "")) <= 30:
            return "Gmail manzili noto'g'ri: faqat lotin harflari, raqamlar va nuqta (6–30 belgi)"
        return None  # Gmail domeni aniq mavjud — DNS so'rovi shart emas
    if domain in KNOWN_DOMAINS or not dns:
        return None
    try:
        # Tarmoq vaqti tugasa, email_validator manzilni qabul qiladi — xizmat to'xtab qolmaydi
        validate_email(email, check_deliverability=True, timeout=5)
    except EmailUndeliverableError:
        return "Bunday email domeni mavjud emas yoki xat qabul qilmaydi"
    except EmailNotValidError:
        return "Email manzili noto'g'ri"
    return None
