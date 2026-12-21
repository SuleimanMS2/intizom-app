"""single admin

Revision ID: c9f46b984889
Revises: 4737cb4a397d
Create Date: 2026-11-24 13:41:43.546653

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9f46b984889'
down_revision: Union[str, Sequence[str], None] = '4737cb4a397d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Tizimda faqat bitta admin bo'lishi mumkin (qisman unikal indeks)."""
    op.create_index(
        "uq_single_admin",
        "users",
        ["is_admin"],
        unique=True,
        sqlite_where=sa.text("is_admin = 1"),
        postgresql_where=sa.text("is_admin"),
    )


def downgrade() -> None:
    op.drop_index("uq_single_admin", table_name="users")
