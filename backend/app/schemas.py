import datetime as dt
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

Prayer = Literal["fajr", "dhuhr", "asr", "maghrib", "isha"]
TimeOfDay = Literal["morning", "afternoon", "evening", "anytime", "fajr", "dhuhr", "asr", "maghrib", "isha"]
HabitColor = Literal["sage", "sky", "lavender", "peach", "sand", "rose", "teal"]
TimeStr = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
# Odat vaqt bloki davomiyligi: 5 daqiqadan 12 soatgacha (yarim tundan o'tishi mumkin)
BlockMinutes = Annotated[int, Field(ge=5, le=720)]


def _strip_required(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Bo'sh bo'lmasligi kerak")
    return v


def _clean_days(v: list[int]) -> list[int]:
    days = sorted(set(v))
    if not days:
        raise ValueError("Kamida bitta kun tanlang")
    if any(d < 0 or d > 6 for d in days):
        raise ValueError("Kun 0 (dushanba) dan 6 (yakshanba) gacha bo'lishi kerak")
    return days


def _as_utc(v: dt.datetime) -> dt.datetime:
    # SQLite vaqt mintaqasini saqlamaydi: bunday qiymatlar UTC deb olinadi
    return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)


UtcDatetime = Annotated[dt.datetime, AfterValidator(_as_utc)]

Name = Annotated[str, Field(min_length=1, max_length=100), AfterValidator(_strip_required)]
Title = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(_strip_required)]
Days = Annotated[list[int], AfterValidator(_clean_days)]


def _check_region(v: str) -> str:
    from .prayer import REGIONS

    if v not in REGIONS:
        raise ValueError("Noma'lum hudud")
    return v


RegionKey = Annotated[str, AfterValidator(_check_region)]


# ---------- Auth ----------


class RegisterIn(BaseModel):
    name: Name
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    identity: str
    prayer_mode: bool
    region: str
    show_stats: bool
    show_finance: bool
    is_admin: bool
    created_at: UtcDatetime


class UserUpdate(BaseModel):
    name: Name | None = None
    identity: str | None = Field(default=None, max_length=300)
    prayer_mode: bool | None = None
    region: RegionKey | None = None
    show_stats: bool | None = None
    show_finance: bool | None = None


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Habits ----------


class HabitIn(BaseModel):
    name: Name
    icon: str = Field(default="✨", min_length=1, max_length=16)
    color: HabitColor = "sage"
    time_of_day: TimeOfDay = "anytime"
    days: Days = Field(default_factory=lambda: list(range(7)))
    cue: str = Field(default="", max_length=200)
    two_minute: str = Field(default="", max_length=200)
    start_date: dt.date | None = None
    block_start: TimeStr | None = None
    block_minutes: BlockMinutes | None = None

    @model_validator(mode="after")
    def _block_pair(self) -> "HabitIn":
        if (self.block_start is None) != (self.block_minutes is None):
            raise ValueError("Vaqt bloki uchun boshlanish va davomiylik birga beriladi")
        return self


class HabitUpdate(BaseModel):
    name: Name | None = None
    icon: str | None = Field(default=None, min_length=1, max_length=16)
    color: HabitColor | None = None
    time_of_day: TimeOfDay | None = None
    days: Days | None = None
    cue: str | None = Field(default=None, max_length=200)
    two_minute: str | None = Field(default=None, max_length=200)
    archived: bool | None = None
    sort_order: int | None = None
    # null yuborilsa vaqt bloki butunlay olib tashlanadi
    block_start: TimeStr | None = None
    block_minutes: BlockMinutes | None = None


class HabitOut(BaseModel):
    id: int
    name: str
    icon: str
    color: HabitColor
    time_of_day: TimeOfDay
    days: list[int]
    cue: str
    two_minute: str
    archived: bool
    sort_order: int
    start_date: dt.date
    # So'ralgan kunga nisbatan
    scheduled: bool
    done: bool
    # Bugungi kunga nisbatan
    current_streak: int
    best_streak: int
    total_done: int
    rate_30: float
    recent: list[dt.date]  # oxirgi 28 kunda bajarilgan kunlar
    # Odatiy vaqt bloki va so'ralgan kundagi amaldagi blok (siljitilgan bo'lsa shu kunniki)
    block_start: str | None
    block_minutes: int | None
    day_block_start: str | None
    day_block_minutes: int | None
    day_block_moved: bool


# ---------- Tasks ----------


class TaskIn(BaseModel):
    title: Title
    date: dt.date
    time: TimeStr | None = None
    slot: Prayer | None = None
    important: bool = False


class TaskUpdate(BaseModel):
    title: Title | None = None
    date: dt.date | None = None
    time: TimeStr | None = None
    slot: Prayer | None = None
    done: bool | None = None
    important: bool | None = None
    sort_order: int | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    date: dt.date
    time: str | None
    slot: str | None
    done: bool
    important: bool
    sort_order: int
    created_at: UtcDatetime


class DaySummary(BaseModel):
    date: dt.date
    total: int
    done: int


# ---------- Stats ----------


class HeatDay(BaseModel):
    date: dt.date
    scheduled: int
    done: int


class HabitStatOut(BaseModel):
    id: int
    name: str
    icon: str
    color: HabitColor
    current_streak: int
    best_streak: int
    total_done: int
    rate_30: float


class StatsOut(BaseModel):
    today: dt.date
    habits_active: int
    today_scheduled: int
    today_done: int
    best_streak: int
    total_done: int
    avg_rate_30: float
    tasks_done_30: int
    tasks_total_30: int
    prayers_done_7: int  # oxirgi 7 kunda o'qilgan namozlar (35 tadan)
    heatmap: list[HeatDay]
    weekdays: list[float]  # dushanba..yakshanba, oxirgi 8 hafta
    habits: list[HabitStatOut]


# ---------- Prayer ----------


class RegionOut(BaseModel):
    key: str
    name: str
    jamoat_months: list[str]  # rasmiy jamoat jadvali bor oylar, masalan ["2026-11"]


class PrayerDayOut(BaseModel):
    date: dt.date
    region: str
    region_name: str
    times: dict[str, str]  # kirish vaqtlari: fajr, sunrise, dhuhr, asr, maghrib, isha -> "HH:MM"
    jamoat: dict[str, str] | None  # masjidda jamoat vaqtlari (rasmiy jadval bo'lsa)
    done: list[str]  # o'qilgan namozlar
    is_friday: bool


# ---------- Notes (Qoralama) ----------

NoteColor = Literal["default", "sage", "teal", "sky", "lavender", "rose", "peach", "sand"]
NoteFont = Literal["sans", "serif", "mono"]
NoteSize = Literal["sm", "md", "lg"]


class NoteIn(BaseModel):
    title: str = Field(default="", max_length=200)
    content: str = Field(default="", max_length=500_000)
    content_text: str = Field(default="", max_length=200_000)
    color: NoteColor = "default"
    font: NoteFont = "sans"
    font_size: NoteSize = "md"
    pinned: bool = False
    checks_total: int = Field(default=0, ge=0)
    checks_done: int = Field(default=0, ge=0)


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    content: str | None = Field(default=None, max_length=500_000)
    content_text: str | None = Field(default=None, max_length=200_000)
    color: NoteColor | None = None
    font: NoteFont | None = None
    font_size: NoteSize | None = None
    pinned: bool | None = None
    archived: bool | None = None
    checks_total: int | None = Field(default=None, ge=0)
    checks_done: int | None = Field(default=None, ge=0)


class NoteSummary(BaseModel):
    """Ro'yxat uchun: to'liq hujjatsiz, qisqa ko'rinish bilan."""

    id: int
    title: str
    preview: str
    color: str
    font: str
    font_size: str
    pinned: bool
    archived: bool
    checks_total: int
    checks_done: int
    created_at: UtcDatetime
    updated_at: UtcDatetime


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    content_text: str
    color: str
    font: str
    font_size: str
    pinned: bool
    archived: bool
    checks_total: int
    checks_done: int
    created_at: UtcDatetime
    updated_at: UtcDatetime


# ---------- Fikr-mulohaza (taklif / xato) ----------

FeedbackKind = Literal["idea", "bug", "other"]
FeedbackStatus = Literal["new", "seen", "done", "rejected"]


class FeedbackIn(BaseModel):
    kind: FeedbackKind = "idea"
    message: Annotated[str, Field(min_length=3, max_length=5000), AfterValidator(_strip_required)]
    rating: int | None = Field(default=None, ge=1, le=5)
    platform: Literal["web", "android", "ios"] = "web"
    app_version: str = Field(default="", max_length=20)
    locale: str = Field(default="uz", max_length=5)


class FeedbackOut(BaseModel):
    id: int
    kind: str
    message: str
    rating: int | None
    platform: str
    app_version: str
    locale: str
    status: str
    admin_note: str
    user_id: int | None
    user_name: str | None
    user_email: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class FeedbackUpdate(BaseModel):
    status: FeedbackStatus | None = None
    admin_note: str | None = Field(default=None, max_length=5000)


# ---------- Fokus (pomodoro) ----------


class FocusIn(BaseModel):
    date: dt.date
    started_at: dt.datetime
    minutes: int = Field(ge=1, le=180)
    habit_id: int | None = None
    task_id: int | None = None


class FocusSessionOut(BaseModel):
    id: int
    date: dt.date
    started_at: dt.datetime
    minutes: int
    label: str
    habit_id: int | None
    task_id: int | None


class FocusTotal(BaseModel):
    count: int = 0
    minutes: int = 0


class FocusDay(FocusTotal):
    date: dt.date


class FocusStats(BaseModel):
    today: FocusTotal
    week: FocusTotal
    month: FocusTotal
    # Joriy oyning o'tgan kunlari bo'yicha kuniga o'rtacha sessiya
    avg_daily: float
    # Joriy hafta (dushanba–yakshanba)
    week_days: list[FocusDay]
    recent: list[FocusSessionOut]


# ---------- Moliya ----------

FinanceKind = Literal["expense", "income"]
FinanceColor = HabitColor
# Bir martalik yozuv uchun yuqori chegara: 100 milliard so'm
MAX_AMOUNT = 100_000_000_000


class FinanceCategoryIn(BaseModel):
    kind: FinanceKind
    name: Annotated[str, Field(max_length=60), AfterValidator(_strip_required)]
    icon: str = Field(default="", max_length=16)
    color: FinanceColor = "sage"


class FinanceCategoryPatch(BaseModel):
    name: Annotated[str, Field(max_length=60), AfterValidator(_strip_required)] | None = None
    icon: str | None = Field(default=None, max_length=16)
    color: FinanceColor | None = None
    archived: bool | None = None


class FinanceCategoryOut(BaseModel):
    id: int
    kind: FinanceKind
    key: str | None
    name: str
    icon: str
    color: str
    archived: bool


class FinanceEntryIn(BaseModel):
    kind: FinanceKind
    amount: int = Field(gt=0, le=MAX_AMOUNT)
    category_id: int | None = None
    date: dt.date
    note: str = Field(default="", max_length=200)


class FinanceEntryPatch(BaseModel):
    kind: FinanceKind | None = None
    amount: int | None = Field(default=None, gt=0, le=MAX_AMOUNT)
    category_id: int | None = None
    date: dt.date | None = None
    note: str | None = Field(default=None, max_length=200)


class FinanceEntryOut(BaseModel):
    id: int
    kind: FinanceKind
    amount: int
    category_id: int | None
    date: dt.date
    note: str


class FinanceCategoryTotal(BaseModel):
    category_id: int | None
    kind: FinanceKind
    total: int
    count: int


class FinanceDay(BaseModel):
    date: dt.date
    income: int = 0
    expense: int = 0


class FinanceSummary(BaseModel):
    start: dt.date
    end: dt.date
    income: int
    expense: int
    balance: int
    count: int
    by_category: list[FinanceCategoryTotal]
    days: list[FinanceDay]
    # Oldingi xuddi shunday uzunlikdagi davr (taqqoslash uchun)
    prev_income: int
    prev_expense: int


# ---------- Umumiy sozlamalar (admin) ----------


class Features(BaseModel):
    notes: bool = True
    prayer: bool = True
    stats: bool = True
    timer: bool = True
    finance: bool = True
    # Eslatmalar hozircha o'chiq — keyinchalik premium funksiya sifatida yoqiladi
    notifications: bool = False


class AnnouncementText(BaseModel):
    uz: str = Field(default="", max_length=500)
    ru: str = Field(default="", max_length=500)
    en: str = Field(default="", max_length=500)


class Announcement(BaseModel):
    active: bool = False
    tone: Literal["info", "success", "warning"] = "info"
    text: AnnouncementText = Field(default_factory=AnnouncementText)
    # Har saqlashda oshadi — foydalanuvchi yopgan e'lon yangilansa yana chiqadi
    version: int = 0


class AppConfig(BaseModel):
    features: Features = Field(default_factory=Features)
    announcement: Announcement = Field(default_factory=Announcement)


# ---------- Admin ----------


class AdminStats(BaseModel):
    users_total: int
    users_new_7d: int
    active_today: int
    active_7d: int
    blocked: int
    feedback_new: int
    feedback_total: int
    habits_total: int
    tasks_total: int
    notes_total: int


class AdminUserOut(BaseModel):
    id: int
    email: str
    name: str
    is_admin: bool
    is_active: bool
    prayer_mode: bool
    region: str
    created_at: UtcDatetime
    last_seen_at: Annotated[dt.datetime | None, AfterValidator(lambda v: _as_utc(v) if v else v)]
    habits: int
    tasks: int
    notes: int


class AdminUsersPage(BaseModel):
    total: int
    items: list[AdminUserOut]


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None


def _check_range(v: int) -> int:
    if v not in (7, 30, 90):
        raise ValueError("Davr 7, 30 yoki 90 kun bo'lishi kerak")
    return v


# Statistika davri (kun). Literal[7, 30, 90] so'rov satridagi "7" ni qabul qilmaydi
AdminRange = Annotated[int, AfterValidator(_check_range)]


class AdminDayPoint(BaseModel):
    day: dt.date
    active: int  # shu kuni biror amal qilgan foydalanuvchilar
    actions: int  # belgilangan odat, vazifa, fokus, moliya yozuvi, qayd, namoz, qazo
    signups: int


class AdminCount(BaseModel):
    key: str
    label: str = ""  # faqat foydalanuvchi nomi kabi tarjima qilinmaydigan kalitlar uchun
    value: int


class AdminUsage(BaseModel):
    habits_active: int
    habit_checkins: int
    tasks_created: int
    tasks_done: int
    focus_sessions: int
    focus_minutes: int
    finance_entries: int
    notes_total: int
    notes_created: int
    prayers_marked: int
    prayer_mode_users: int
    qaza_done: int
    feedback_total: int
    feedback_new: int
    feedback_period: int


class AdminAnalytics(BaseModel):
    range: int
    today: dt.date  # Toshkent vaqti bo'yicha
    online: int
    today_seen: int
    today_signups: int
    today_actions: int
    users_total: int
    users_new: int
    users_active: int  # davr ichida biror amal qilganlar
    wau: int
    mau: int
    blocked: int
    actions: int
    days: list[AdminDayPoint]
    features: list[AdminCount]  # bo'lim -> uni ishlatgan foydalanuvchilar
    top_users: list[AdminCount]  # foydalanuvchi -> amallar soni
    regions: list[AdminCount]  # namoz rejimidagilar viloyat bo'yicha
    usage: AdminUsage
    recent_users: list[AdminUserOut]


# ---------- Hisob xavfsizligi ----------


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)


class EmailChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    email: EmailStr


# ---------- Qazo namozlar ----------

QazaPrayer = Literal["fajr", "dhuhr", "asr", "maghrib", "isha", "witr"]
Month = Annotated[int, Field(ge=1, le=12)]
Year = Annotated[int, Field(ge=1930, le=2100)]


class QazaPlanIn(BaseModel):
    mode: Literal["calc", "manual"] = "calc"
    puberty_year: Year | None = None
    puberty_month: Month | None = None
    regular_year: Year | None = None
    regular_month: Month | None = None
    haid_days: int = Field(default=0, ge=0, le=15)
    nifas_days: int = Field(default=0, ge=0, le=2000)
    include_witr: bool = True
    # mode=manual: har namoz uchun qolgan qazo soni
    counts: dict[QazaPrayer, Annotated[int, Field(ge=0, le=100_000)]] = {}


class QazaPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    mode: str
    puberty_year: int | None
    puberty_month: int | None
    regular_year: int | None
    regular_month: int | None
    haid_days: int
    nifas_days: int
    include_witr: bool


class QazaItemOut(BaseModel):
    prayer: QazaPrayer
    total: int  # base + added
    done: int
    remaining: int


class QazaOut(BaseModel):
    plan: QazaPlanOut | None
    days: int  # hisoblangan qazo kunlari
    items: list[QazaItemOut]
    today_done: int
    week_done: int


class QazaAdjust(BaseModel):
    kind: Literal["done", "added"]
    # Odatda +1; bekor qilish — manfiy
    delta: int = Field(ge=-1000, le=1000)


class HabitLogsOut(BaseModel):
    habit_id: int
    dates: list[dt.date]


class HabitBlockIn(BaseModel):
    block_start: TimeStr
    block_minutes: BlockMinutes


class HabitBlockOut(BaseModel):
    habit_id: int
    date: dt.date
    block_start: str
    block_minutes: int


# ---------- API kalitlar (MCP) ----------


class ApiTokenIn(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=80), AfterValidator(_strip_required)]


class ApiTokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    prefix: str
    last_used_at: Annotated[dt.datetime | None, AfterValidator(lambda v: _as_utc(v) if v else v)]
    created_at: UtcDatetime


class ApiTokenCreated(ApiTokenOut):
    token: str
