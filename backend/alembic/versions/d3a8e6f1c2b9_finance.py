"""finance: categories and entries

Revision ID: d3a8e6f1c2b9
Revises: b7d1f0c3a5e2
Create Date: 2026-11-27 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd3a8e6f1c2b9'
down_revision: Union[str, Sequence[str], None] = 'b7d1f0c3a5e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('finance_categories',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('key', sa.String(length=30), nullable=True),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('icon', sa.String(length=16), nullable=False),
    sa.Column('color', sa.String(length=20), nullable=False),
    sa.Column('sort', sa.Integer(), nullable=False),
    sa.Column('archived', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('finance_categories', schema=None) as batch_op:
        batch_op.create_index('ix_finance_categories_user', ['user_id'], unique=False)

    op.create_table('finance_entries',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.Integer(), nullable=True),
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('note', sa.String(length=200), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['finance_categories.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('finance_entries', schema=None) as batch_op:
        batch_op.create_index('ix_finance_entries_user_date', ['user_id', 'date'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('finance_entries', schema=None) as batch_op:
        batch_op.drop_index('ix_finance_entries_user_date')
    op.drop_table('finance_entries')
    with op.batch_alter_table('finance_categories', schema=None) as batch_op:
        batch_op.drop_index('ix_finance_categories_user')
    op.drop_table('finance_categories')
