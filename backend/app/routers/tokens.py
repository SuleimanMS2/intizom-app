"""Shaxsiy API kalitlar: MCP server va tashqi AI klientlar (Claude, ChatGPT, Gemini) uchun."""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from ..deps import DB, SessionUser
from ..models import ApiToken
from ..schemas import ApiTokenCreated, ApiTokenIn, ApiTokenOut
from ..security import generate_api_token

router = APIRouter(prefix="/api/tokens", tags=["tokens"])

MAX_TOKENS_PER_USER = 20


@router.get("", response_model=list[ApiTokenOut])
def list_tokens(user: SessionUser, db: DB) -> list[ApiToken]:
    rows = db.scalars(
        select(ApiToken)
        .where(ApiToken.user_id == user.id)
        .order_by(ApiToken.created_at.desc(), ApiToken.id.desc())
    ).all()
    return list(rows)


@router.post("", response_model=ApiTokenCreated, status_code=status.HTTP_201_CREATED)
def create_token(body: ApiTokenIn, user: SessionUser, db: DB) -> ApiTokenCreated:
    count = db.scalar(select(func.count(ApiToken.id)).where(ApiToken.user_id == user.id)) or 0
    if count >= MAX_TOKENS_PER_USER:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Ko'pi bilan 20 ta API kalit yaratish mumkin",
        )
    raw, prefix, token_hash = generate_api_token()
    row = ApiToken(user_id=user.id, name=body.name, prefix=prefix, token_hash=token_hash)
    db.add(row)
    db.commit()
    db.refresh(row)
    return ApiTokenCreated(
        id=row.id,
        name=row.name,
        prefix=row.prefix,
        last_used_at=row.last_used_at,
        created_at=row.created_at,
        token=raw,
    )


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_token(token_id: int, user: SessionUser, db: DB) -> Response:
    row = db.get(ApiToken, token_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "API kalit topilmadi")
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
