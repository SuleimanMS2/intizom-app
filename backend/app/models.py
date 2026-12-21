import datetime as dt

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # Tizimda faqat bitta admin bo'lishi mumkin
        Index(
            "uq_single_admin",
            "is_admin",
            unique=True,
            sqlite_where=text("is_admin = 1"),
            postgresql_where=text("is_admin"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    # "Men qanday odam bo'lishni xohlayman" — shaxsiyatga asoslangan odatlar
    identity: Mapped[str] = mapped_column(String(300), default="")
    # Namoz rejimi: yoqilsa, kun 5 vaqt namoz atrofida tuziladi
    prayer_mode: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    region: Mapped[str] = mapped_column(String(30), default="toshkent-sh", server_default="toshkent-sh")
    # Qo'shimcha bo'limlar menyuda ko'rinadimi (foydalanuvchi profilda o'zi yoqadi)
    show_stats: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    show_finance: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Admin panelga kirish (faqat server buyrug'i bilan beriladi: python -m app.cli make-admin)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Bloklangan foydalanuvchi kira olmaydi
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    last_seen_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    habits: Mapped[list["Habit"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class Habit(Base):
    __tablename__ = "habits"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    icon: Mapped[str] = mapped_column(String(16), default="✨")
    color: Mapped[str] = mapped_column(String(20), default="sage")
    # morning | afternoon | evening | anytime — yoki namozdan keyin:
    # fajr | dhuhr | asr | maghrib | isha
    time_of_day: Mapped[str] = mapped_column(String(16), default="anytime")
    # Hafta kunlari: "0123456" (0 = dushanba ... 6 = yakshanba)
    days: Mapped[str] = mapped_column(String(7), default="0123456")
    # Signal: qachon va qayerda bajariladi
    cue: Mapped[str] = mapped_column(String(200), default="")
    # 2 daqiqalik qoida: odatning eng kichik versiyasi
    two_minute: Mapped[str] = mapped_column(String(200), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    start_date: Mapped[dt.date] = mapped_column(Date)
    # Aniq vaqt bloki (Ritm24 jadvali): boshlanishi "HH:MM" va davomiyligi daqiqada.
    # Ikkalasi birga bor yoki birga yo'q. Alohida kunlar HabitBlockOverride da siljiydi.
    block_start: Mapped[str | None] = mapped_column(String(5), nullable=True)
    block_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="habits")
    logs: Mapped[list["HabitLog"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", passive_deletes=True
    )
    block_overrides: Mapped[list["HabitBlockOverride"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def weekdays(self) -> list[int]:
        return sorted({int(c) for c in self.days})


class HabitLog(Base):
    __tablename__ = "habit_logs"
    __table_args__ = (UniqueConstraint("habit_id", "date", name="uq_habit_log_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(
        ForeignKey("habits.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[dt.date] = mapped_column(Date)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    habit: Mapped[Habit] = relationship(back_populates="logs")


class HabitBlockOverride(Base):
    """Bitta kun uchun odat vaqt blokini siljitish; boshqa kunlar o'zgarmaydi."""

    __tablename__ = "habit_block_overrides"
    __table_args__ = (UniqueConstraint("habit_id", "date", name="uq_habit_block_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(
        ForeignKey("habits.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[dt.date] = mapped_column(Date)
    block_start: Mapped[str] = mapped_column(String(5))
    block_minutes: Mapped[int] = mapped_column(Integer)

    habit: Mapped[Habit] = relationship(back_populates="block_overrides")


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (Index("ix_tasks_user_date", "user_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    date: Mapped[dt.date] = mapped_column(Date)
    time: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "HH:MM"
    # Namozdan keyingi vaqt bo'lagi (fajr..isha), vaqt o'rniga ishlatiladi
    slot: Mapped[str | None] = mapped_column(String(16), nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    important: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="tasks")


class Note(Base):
    """Qoralama: erkin qaydlar, bozor/dori ro'yxatlari va h.k."""

    __tablename__ = "notes"
    __table_args__ = (Index("ix_notes_user_updated", "user_id", "updated_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200), default="")
    # Muharrir hujjati (TipTap/ProseMirror JSON) — matn shu yerda saqlanadi
    content: Mapped[str] = mapped_column(Text, default="")
    # Qidiruv va karta ko'rinishi uchun oddiy matn
    content_text: Mapped[str] = mapped_column(Text, default="")
    color: Mapped[str] = mapped_column(String(20), default="default")
    font: Mapped[str] = mapped_column(String(10), default="sans")  # sans | serif | mono
    font_size: Mapped[str] = mapped_column(String(4), default="md")  # sm | md | lg
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    # Ro'yxat (checklist) bandlari: jami va belgilangan
    checks_total: Mapped[int] = mapped_column(Integer, default=0)
    checks_done: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PrayerLog(Base):
    """O'qilgan namozlar belgisi."""

    __tablename__ = "prayer_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "date", "prayer", name="uq_prayer_log"),
        Index("ix_prayer_logs_user_date", "user_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    date: Mapped[dt.date] = mapped_column(Date)
    prayer: Mapped[str] = mapped_column(String(10))  # fajr | dhuhr | asr | maghrib | isha
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class QazaPlan(Base):
    """Qazo namozlar hisobi: balog'at va muntazam o'qishni boshlagan oy."""

    __tablename__ = "qaza_plans"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    mode: Mapped[str] = mapped_column(String(10), default="calc")  # calc | manual
    puberty_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    puberty_month: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1..12, noma'lum — None
    regular_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    regular_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Ayollar uchun: oyiga o'rtacha hayz kunlari va jami nifos kunlari (bu kunlarda qazo yo'q)
    haid_days: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    nifas_days: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    include_witr: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QazaCount(Base):
    """Har bir namoz bo'yicha: hisoblangan (base) + qo'shilgan (added) − o'qilgan (done)."""

    __tablename__ = "qaza_counts"
    __table_args__ = (UniqueConstraint("user_id", "prayer", name="uq_qaza_count"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    prayer: Mapped[str] = mapped_column(String(10))  # fajr..isha | witr
    base: Mapped[int] = mapped_column(Integer, default=0)
    added: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)


class QazaLog(Base):
    """Qazo o'qilgani yoki qo'shilgani tarixi (haftalik sanoq va bekor qilish uchun)."""

    __tablename__ = "qaza_logs"
    __table_args__ = (Index("ix_qaza_logs_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    prayer: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(6))  # done | added
    delta: Mapped[int] = mapped_column(Integer)  # bekor qilinganda manfiy
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Feedback(Base):
    """Foydalanuvchi taklifi yoki xato haqida xabari — faqat adminga ko'rinadi."""

    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_status_created", "status", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Foydalanuvchi o'chirilsa ham taklif saqlanib qoladi
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(10), default="idea")  # idea | bug | other
    message: Mapped[str] = mapped_column(Text)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1..5
    platform: Mapped[str] = mapped_column(String(10), default="web")  # web | android | ios
    app_version: Mapped[str] = mapped_column(String(20), default="")
    locale: Mapped[str] = mapped_column(String(5), default="uz")
    status: Mapped[str] = mapped_column(String(10), default="new")  # new | seen | done | rejected
    admin_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AppSetting(Base):
    """Admin boshqaradigan umumiy sozlamalar (bo'limlar, e'lon) — kalit: JSON qiymat."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="{}")
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FocusSession(Base):
    """Tugallangan fokus (pomodoro) sessiyasi. Tanaffuslar saqlanmaydi."""

    __tablename__ = "focus_sessions"
    __table_args__ = (Index("ix_focus_sessions_user_date", "user_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Foydalanuvchining mahalliy sanasi (statistika shu bo'yicha)
    date: Mapped[dt.date] = mapped_column(Date)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    minutes: Mapped[int] = mapped_column(Integer)
    # Qaysi odat yoki vazifa ustida ishlangan (ixtiyoriy); o'chirilsa ham tarix qoladi
    habit_id: Mapped[int | None] = mapped_column(ForeignKey("habits.id", ondelete="SET NULL"), nullable=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    label: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FinanceCategory(Base):
    """Moliya kategoriyasi (xarajat yoki daromad). Standartlari `key` bilan, nomi frontendda tarjima qilinadi."""

    __tablename__ = "finance_categories"
    __table_args__ = (Index("ix_finance_categories_user", "user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(10))  # expense | income
    # Standart kategoriya kaliti (masalan, "car"); foydalanuvchi yaratganida — None
    key: Mapped[str | None] = mapped_column(String(30), nullable=True)
    name: Mapped[str] = mapped_column(String(60), default="")
    icon: Mapped[str] = mapped_column(String(16), default="")
    color: Mapped[str] = mapped_column(String(20), default="sage")
    sort: Mapped[int] = mapped_column(Integer, default=0)
    # O'chirilgan kategoriya tarix uchun saqlanadi, lekin tanlovda ko'rinmaydi
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FinanceEntry(Base):
    """Bitta kirim yoki chiqim. Summa so'mda, butun son."""

    __tablename__ = "finance_entries"
    __table_args__ = (Index("ix_finance_entries_user_date", "user_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(10))  # expense | income
    amount: Mapped[int] = mapped_column(BigInteger)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("finance_categories.id", ondelete="SET NULL"), nullable=True
    )
    date: Mapped[dt.date] = mapped_column(Date)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ApiToken(Base):
    """Shaxsiy API kalit (MCP va tashqi AI klientlar uchun). Faqat SHA-256 xeshi saqlanadi."""

    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    prefix: Mapped[str] = mapped_column(String(16))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    last_used_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
