"""habit time blocks: default block on habits + per-day overrides

Revision ID: f1a7c3e9b2d4
Revises: e5b2c9d4f7a1
Create Date: 2026-12-02 08:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f1a7c3e9b2d4'
down_revision: Union[str, Sequence[str], None] = 'e5b2c9d4f7a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Faqat yangi bo'sh ustunlar va yangi jadval: mavjud odatlar va eski klientlar o'zgarishsiz ishlaydi.
    with op.batch_alter_table('habits', schema=None) as batch_op:
        batch_op.add_column(sa.Column('block_start', sa.String(length=5), nullable=True))
        batch_op.add_column(sa.Column('block_minutes', sa.Integer(), nullable=True))

    op.create_table(
        'habit_block_overrides',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('habit_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('block_start', sa.String(length=5), nullable=False),
        sa.Column('block_minutes', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['habit_id'], ['habits.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('habit_id', 'date', name='uq_habit_block_day'),
    )
    with op.batch_alter_table('habit_block_overrides', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_habit_block_overrides_habit_id'), ['habit_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('habit_block_overrides', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_habit_block_overrides_habit_id'))
    op.drop_table('habit_block_overrides')
    with op.batch_alter_table('habits', schema=None) as batch_op:
        batch_op.drop_column('block_minutes')
        batch_op.drop_column('block_start')
