"""API xato xabarlarini foydalanuvchi tiliga tarjima qilish (Accept-Language: uz | uz-Cyrl | ru | en).

Kodda xabarlar o'zbekcha yoziladi; javob qaytishidan oldin bitta joyda tarjima qilinadi.
"""

from fastapi import Request

from .translit import to_cyrillic

# kr — o'zbek kirill: matnlar o'zbekchadan avtomatik o'giriladi
SUPPORTED = ("uz", "kr", "ru", "en")

MESSAGES: dict[str, dict[str, str]] = {
    "Bu email bilan allaqachon ro'yxatdan o'tilgan": {
        "ru": "Этот email уже зарегистрирован",
        "en": "This email is already registered",
    },
    "Email manzilida xato bor: domen noto'g'ri yozilganga o'xshaydi": {
        "ru": "В адресе email ошибка: похоже, домен написан неправильно",
        "en": "There's a typo in the email: the domain looks misspelled",
    },
    "Gmail manzili noto'g'ri: faqat lotin harflari, raqamlar va nuqta (6–30 belgi)": {
        "ru": "Неверный адрес Gmail: только латинские буквы, цифры и точки (6–30 символов)",
        "en": "Invalid Gmail address: only Latin letters, digits and dots (6–30 characters)",
    },
    "Bunday email domeni mavjud emas yoki xat qabul qilmaydi": {
        "ru": "Такой почтовый домен не существует или не принимает письма",
        "en": "This email domain doesn't exist or doesn't accept mail",
    },
    "Email manzili noto'g'ri": {"ru": "Неверный адрес email", "en": "Invalid email address"},
    "Email yoki parol noto'g'ri": {
        "ru": "Неверный email или пароль",
        "en": "Incorrect email or password",
    },
    "Sessiya tugagan. Iltimos, qaytadan kiring.": {
        "ru": "Сессия истекла. Пожалуйста, войдите снова.",
        "en": "Your session has expired. Please sign in again.",
    },
    "Odat topilmadi": {"ru": "Привычка не найдена", "en": "Habit not found"},
    "Vazifa topilmadi": {"ru": "Задача не найдена", "en": "Task not found"},
    "Kelajakdagi kun uchun belgilab bo'lmaydi": {
        "ru": "Нельзя отметить будущий день",
        "en": "You can't mark a future day",
    },
    "Vaqt bloki uchun boshlanish va davomiylik birga beriladi": {
        "ru": "Для блока времени укажите и начало, и длительность",
        "en": "A time block needs both a start time and a duration",
    },
    "Bu kun odat jadvalida yo'q": {
        "ru": "Этого дня нет в расписании привычки",
        "en": "This day isn't in the habit's schedule",
    },
    "Sana oralig'i noto'g'ri (ko'pi 62 kun)": {
        "ru": "Неверный диапазон дат (не более 62 дней)",
        "en": "Invalid date range (62 days max)",
    },
    "Bunday namoz yo'q": {"ru": "Такого намаза нет", "en": "No such prayer"},
    "Qayd topilmadi": {"ru": "Заметка не найдена", "en": "Note not found"},
    "Balog'at va muntazam o'qish yilini kiriting": {
        "ru": "Укажите год совершеннолетия и год начала регулярных намазов",
        "en": "Enter the year of maturity and the year you started praying regularly",
    },
    "Muntazam o'qish sanasi kelajakda bo'lmasligi kerak": {
        "ru": "Дата начала регулярных намазов не может быть в будущем",
        "en": "The date you started praying regularly can't be in the future",
    },
    "Muntazam o'qish balog'atdan keyin boshlangan bo'lishi kerak": {
        "ru": "Регулярные намазы должны начинаться после совершеннолетия",
        "en": "Regular prayer must start after the age of maturity",
    },
    "Bu namozdan qazo qolmagan": {
        "ru": "По этому намазу каза не осталось",
        "en": "No missed prayers left for this one",
    },
    "Qiymat noto'g'ri": {"ru": "Неверное значение", "en": "Invalid value"},
    "Avval qazo hisobini kiriting": {
        "ru": "Сначала рассчитайте каза-намазы",
        "en": "Set up your missed prayer count first",
    },
    "Hisobingiz bloklangan. Administrator bilan bog'laning.": {
        "ru": "Ваш аккаунт заблокирован. Свяжитесь с администратором.",
        "en": "Your account is blocked. Please contact the administrator.",
    },
    "Bu bo'lim faqat administrator uchun": {
        "ru": "Этот раздел только для администратора",
        "en": "This section is for administrators only",
    },
    "Foydalanuvchi topilmadi": {"ru": "Пользователь не найден", "en": "User not found"},
    "O'z hisobingizni bu yerdan o'zgartirib bo'lmaydi": {
        "ru": "Нельзя изменить собственный аккаунт отсюда",
        "en": "You can't change your own account here",
    },
    "Boshqa administratorni bu yerdan o'zgartirib bo'lmaydi": {
        "ru": "Нельзя изменить другого администратора отсюда",
        "en": "You can't change another administrator here",
    },
    "Xabar topilmadi": {"ru": "Сообщение не найдено", "en": "Message not found"},
    "Joriy parol noto'g'ri": {"ru": "Неверный текущий пароль", "en": "Current password is incorrect"},
    "Fokus sessiyasi topilmadi": {"ru": "Сессия фокуса не найдена", "en": "Focus session not found"},
    "Kategoriya topilmadi": {"ru": "Категория не найдена", "en": "Category not found"},
    "Yozuv topilmadi": {"ru": "Запись не найдена", "en": "Entry not found"},
    "Kategoriya turi yozuv turiga mos emas": {
        "ru": "Тип категории не совпадает с типом записи",
        "en": "Category type doesn't match the entry type",
    },
    "Davr noto'g'ri: boshlanish sanasi tugashidan keyin": {
        "ru": "Неверный период: начало позже конца",
        "en": "Invalid period: start is after end",
    },
    "Davr juda uzun (ko'pi bilan 1 yil)": {"ru": "Слишком длинный период (не более 1 года)", "en": "Period is too long (1 year at most)"},
    "Bugun juda ko'p xabar yubordingiz. Ertaga qayta urinib ko'ring.": {
        "ru": "Сегодня вы отправили слишком много сообщений. Попробуйте завтра.",
        "en": "You've sent too many messages today. Please try again tomorrow.",
    },
    "Bu amal uchun ilovaga qayta kirib, asosiy sessiyadan foydalaning.": {
        "ru": "Для этого действия войдите в приложение и используйте основную сессию.",
        "en": "Sign in to the app and use your primary session for this action.",
    },
    "API kalit topilmadi": {"ru": "API-ключ не найден", "en": "API key not found"},
    "Ko'pi bilan 20 ta API kalit yaratish mumkin": {
        "ru": "Можно создать не более 20 API-ключей",
        "en": "You can create up to 20 API keys",
    },
}


def request_lang(request: Request) -> str:
    header = request.headers.get("accept-language", "")
    for part in header.split(","):
        tag = part.split(";")[0].strip().lower()
        if tag.startswith("uz-cyrl") or tag == "kr":
            return "kr"
        code = tag[:2]
        if code in SUPPORTED:
            return code
    return "uz"


def translate(message: str, lang: str) -> str:
    if lang == "uz":
        return message
    if lang == "kr":
        return to_cyrillic(message)
    return MESSAGES.get(message, {}).get(lang, message)
