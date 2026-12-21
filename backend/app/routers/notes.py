import datetime as dt

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import or_, select

from ..deps import DB, CurrentUser
from ..models import Note
from ..schemas import NoteColor, NoteIn, NoteOut, NoteSummary, NoteUpdate

router = APIRouter(prefix="/api/notes", tags=["notes"])

PREVIEW_LEN = 280


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _get_note(db: DB, user_id: int, note_id: int) -> Note:
    note = db.get(Note, note_id)
    if note is None or note.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Qayd topilmadi")
    return note


def _summary(n: Note) -> NoteSummary:
    text = n.content_text.strip()
    preview = text if len(text) <= PREVIEW_LEN else text[:PREVIEW_LEN].rstrip() + "…"
    return NoteSummary(
        id=n.id,
        title=n.title,
        preview=preview,
        color=n.color,
        font=n.font,
        font_size=n.font_size,
        pinned=n.pinned,
        archived=n.archived,
        checks_total=n.checks_total,
        checks_done=min(n.checks_done, n.checks_total),
        created_at=n.created_at,
        updated_at=n.updated_at,
    )


@router.get("", response_model=list[NoteSummary])
def list_notes(
    user: CurrentUser,
    db: DB,
    q: str = Query(default="", max_length=100),
    color: NoteColor | None = None,
    archived: bool = False,
    checklist: bool = False,
) -> list[NoteSummary]:
    """Qidiruv sarlavha va matn bo'yicha (katta-kichik harf farqsiz). Qadalganlar birinchi."""
    stmt = select(Note).where(Note.user_id == user.id, Note.archived.is_(archived))
    words = q.split()
    for w in words:
        stmt = stmt.where(
            or_(Note.title.icontains(w, autoescape=True), Note.content_text.icontains(w, autoescape=True))
        )
    if color:
        stmt = stmt.where(Note.color == color)
    if checklist:
        stmt = stmt.where(Note.checks_total > 0)
    stmt = stmt.order_by(Note.pinned.desc(), Note.updated_at.desc(), Note.id.desc())
    return [_summary(n) for n in db.scalars(stmt).all()]


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, user: CurrentUser, db: DB) -> Note:
    return _get_note(db, user.id, note_id)


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(body: NoteIn, user: CurrentUser, db: DB) -> Note:
    now = _now()
    note = Note(user_id=user.id, created_at=now, updated_at=now, **body.model_dump())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.patch("/{note_id}", response_model=NoteOut)
def update_note(note_id: int, body: NoteUpdate, user: CurrentUser, db: DB) -> Note:
    note = _get_note(db, user.id, note_id)
    data = body.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in data.items():
        setattr(note, field, value)
    # Faqat qadash/arxivlash "tahrirlash" hisoblanmaydi — tartib o'zgarmasin
    if set(data) - {"pinned", "archived"}:
        note.updated_at = _now()
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, user: CurrentUser, db: DB) -> Response:
    note = _get_note(db, user.id, note_id)
    db.delete(note)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
