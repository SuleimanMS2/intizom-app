"""Moliya: kunlik xarajat va daromadlar, kategoriyalar va davr bo'yicha statistika."""

import datetime as dt

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..deps import DB, CurrentUser
from ..models import FinanceCategory, FinanceEntry, User
from ..schemas import (
    FinanceCategoryIn,
    FinanceCategoryOut,
    FinanceCategoryPatch,
    FinanceCategoryTotal,
    FinanceDay,
    FinanceEntryIn,
    FinanceEntryOut,
    FinanceEntryPatch,
    FinanceSummary,
)

router = APIRouter(prefix="/api/finance", tags=["finance"])

MAX_DAYS = 366

# Yangi foydalanuvchi uchun standart kategoriyalar: (kalit, belgi, rang)
DEFAULTS: dict[str, list[tuple[str, str, str]]] = {
    "expense": [
        ("daily", "🛒", "sage"),
        ("home", "🏠", "sand"),
        ("car", "🚗", "sky"),
        ("transport", "🚌", "teal"),
        ("bills", "💡", "peach"),
        ("health", "💊", "rose"),
        ("education", "📚", "lavender"),
        ("clothes", "👕", "sky"),
        ("fun", "🎉", "rose"),
        ("other", "📦", "sand"),
    ],
    "income": [
        ("salary", "💼", "sage"),
        ("business", "📈", "teal"),
        ("gift", "🎁", "lavender"),
        ("other", "💰", "sand"),
    ],
}


def _cat_out(c: FinanceCategory) -> FinanceCategoryOut:
    return FinanceCategoryOut(
        id=c.id, kind=c.kind, key=c.key, name=c.name, icon=c.icon, color=c.color, archived=c.archived  # type: ignore[arg-type]
    )


def _entry_out(e: FinanceEntry) -> FinanceEntryOut:
    return FinanceEntryOut(
        id=e.id, kind=e.kind, amount=e.amount, category_id=e.category_id, date=e.date, note=e.note  # type: ignore[arg-type]
    )


def _ensure_defaults(db: Session, user: User) -> None:
    exists = db.scalar(select(FinanceCategory.id).where(FinanceCategory.user_id == user.id).limit(1))
    if exists is not None:
        return
    for kind, items in DEFAULTS.items():
        for i, (key, icon, color) in enumerate(items):
            db.add(FinanceCategory(user_id=user.id, kind=kind, key=key, icon=icon, color=color, sort=i))
    db.commit()


def _own_category(db: Session, user: User, category_id: int) -> FinanceCategory:
    c = db.get(FinanceCategory, category_id)
    if c is None or c.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kategoriya topilmadi")
    return c


def _own_entry(db: Session, user: User, entry_id: int) -> FinanceEntry:
    e = db.get(FinanceEntry, entry_id)
    if e is None or e.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Yozuv topilmadi")
    return e


def _check_category(db: Session, user: User, category_id: int | None, kind: str) -> None:
    if category_id is None:
        return
    if _own_category(db, user, category_id).kind != kind:
        raise HTTPException(422, "Kategoriya turi yozuv turiga mos emas")


def _check_range(start: dt.date, end: dt.date) -> None:
    if start > end:
        raise HTTPException(422, "Davr noto'g'ri: boshlanish sanasi tugashidan keyin")
    if (end - start).days + 1 > MAX_DAYS:
        raise HTTPException(422, "Davr juda uzun (ko'pi bilan 1 yil)")


# ---------- Kategoriyalar ----------


@router.get("/categories", response_model=list[FinanceCategoryOut])
def list_categories(user: CurrentUser, db: DB) -> list[FinanceCategoryOut]:
    _ensure_defaults(db, user)
    rows = db.scalars(
        select(FinanceCategory)
        .where(FinanceCategory.user_id == user.id)
        .order_by(FinanceCategory.kind, FinanceCategory.sort, FinanceCategory.id)
    ).all()
    return [_cat_out(c) for c in rows]


@router.post("/categories", response_model=FinanceCategoryOut, status_code=status.HTTP_201_CREATED)
def add_category(body: FinanceCategoryIn, user: CurrentUser, db: DB) -> FinanceCategoryOut:
    _ensure_defaults(db, user)
    last = db.scalar(
        select(func.max(FinanceCategory.sort)).where(FinanceCategory.user_id == user.id, FinanceCategory.kind == body.kind)
    )
    c = FinanceCategory(
        user_id=user.id, kind=body.kind, name=body.name, icon=body.icon.strip() or "🏷️", color=body.color, sort=(last or 0) + 1
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return _cat_out(c)


@router.patch("/categories/{category_id}", response_model=FinanceCategoryOut)
def update_category(category_id: int, body: FinanceCategoryPatch, user: CurrentUser, db: DB) -> FinanceCategoryOut:
    c = _own_category(db, user, category_id)
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        c.name = data["name"]
    if data.get("icon"):
        c.icon = data["icon"].strip()
    if data.get("color"):
        c.color = data["color"]
    if data.get("archived") is not None:
        c.archived = data["archived"]
    db.commit()
    db.refresh(c)
    return _cat_out(c)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_category(category_id: int, user: CurrentUser, db: DB) -> Response:
    """Kategoriya o'chirilmaydi, arxivlanadi: eski yozuvlar statistikada nomi bilan qoladi."""
    c = _own_category(db, user, category_id)
    c.archived = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Yozuvlar ----------


@router.get("/entries", response_model=list[FinanceEntryOut])
def list_entries(
    user: CurrentUser,
    db: DB,
    start: dt.date = Query(),
    end: dt.date = Query(),
) -> list[FinanceEntryOut]:
    _check_range(start, end)
    rows = db.scalars(
        select(FinanceEntry)
        .where(FinanceEntry.user_id == user.id, FinanceEntry.date >= start, FinanceEntry.date <= end)
        .order_by(FinanceEntry.date.desc(), FinanceEntry.id.desc())
    ).all()
    return [_entry_out(e) for e in rows]


@router.post("/entries", response_model=FinanceEntryOut, status_code=status.HTTP_201_CREATED)
def add_entry(body: FinanceEntryIn, user: CurrentUser, db: DB) -> FinanceEntryOut:
    _check_category(db, user, body.category_id, body.kind)
    e = FinanceEntry(
        user_id=user.id,
        kind=body.kind,
        amount=body.amount,
        category_id=body.category_id,
        date=body.date,
        note=body.note.strip(),
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return _entry_out(e)


@router.patch("/entries/{entry_id}", response_model=FinanceEntryOut)
def update_entry(entry_id: int, body: FinanceEntryPatch, user: CurrentUser, db: DB) -> FinanceEntryOut:
    e = _own_entry(db, user, entry_id)
    data = body.model_dump(exclude_unset=True)
    kind = data.get("kind") or e.kind
    category_id = data["category_id"] if "category_id" in data else e.category_id
    # Tur o'zgarsa va kategoriya berilmasa — eski kategoriya mos kelmaydi
    if kind != e.kind and "category_id" not in data:
        category_id = None
    _check_category(db, user, category_id, kind)
    e.kind = kind
    e.category_id = category_id
    if data.get("amount") is not None:
        e.amount = data["amount"]
    if data.get("date") is not None:
        e.date = data["date"]
    if data.get("note") is not None:
        e.note = data["note"].strip()
    db.commit()
    db.refresh(e)
    return _entry_out(e)


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, user: CurrentUser, db: DB) -> Response:
    e = _own_entry(db, user, entry_id)
    db.delete(e)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Statistika ----------


def _totals(db: Session, user: User, start: dt.date, end: dt.date) -> tuple[int, int]:
    income, expense = db.execute(
        select(
            func.coalesce(func.sum(case((FinanceEntry.kind == "income", FinanceEntry.amount), else_=0)), 0),
            func.coalesce(func.sum(case((FinanceEntry.kind == "expense", FinanceEntry.amount), else_=0)), 0),
        ).where(FinanceEntry.user_id == user.id, FinanceEntry.date >= start, FinanceEntry.date <= end)
    ).one()
    return int(income), int(expense)


@router.get("/summary", response_model=FinanceSummary)
def summary(
    user: CurrentUser,
    db: DB,
    start: dt.date = Query(),
    end: dt.date = Query(),
) -> FinanceSummary:
    _check_range(start, end)
    base = (FinanceEntry.user_id == user.id, FinanceEntry.date >= start, FinanceEntry.date <= end)

    cats = db.execute(
        select(FinanceEntry.category_id, FinanceEntry.kind, func.sum(FinanceEntry.amount), func.count())
        .where(*base)
        .group_by(FinanceEntry.category_id, FinanceEntry.kind)
    ).all()
    by_category = sorted(
        (FinanceCategoryTotal(category_id=c, kind=k, total=int(t or 0), count=n) for c, k, t, n in cats),
        key=lambda x: x.total,
        reverse=True,
    )

    per_day = db.execute(
        select(FinanceEntry.date, FinanceEntry.kind, func.sum(FinanceEntry.amount)).where(*base).group_by(FinanceEntry.date, FinanceEntry.kind)
    ).all()
    days = {start + dt.timedelta(days=i): FinanceDay(date=start + dt.timedelta(days=i)) for i in range((end - start).days + 1)}
    for d, kind, total in per_day:
        setattr(days[d], kind, int(total or 0))

    income = sum(d.income for d in days.values())
    expense = sum(d.expense for d in days.values())
    length = end - start + dt.timedelta(days=1)
    prev_income, prev_expense = _totals(db, user, start - length, start - dt.timedelta(days=1))

    return FinanceSummary(
        start=start,
        end=end,
        income=income,
        expense=expense,
        balance=income - expense,
        count=sum(c.count for c in by_category),
        by_category=by_category,
        days=list(days.values()),
        prev_income=prev_income,
        prev_expense=prev_expense,
    )
