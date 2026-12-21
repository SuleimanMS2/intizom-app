"""user menu sections: show_stats, show_finance

Revision ID: e5b2c9d4f7a1
Revises: d3a8e6f1c2b9
Create Date: 2026-11-27 18:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e5b2c9d4f7a1'
down_revision: Union[str, Sequence[str], None] = 'd3a8e6f1c2b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('show_stats', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('show_finance', sa.Boolean(), server_default=sa.false(), nullable=False))
    # Mavjud foydalanuvchilar Statistikani allaqachon ko'rib yurgan — ularda yoqilgan holda qolsin.
    # Yangi foydalanuvchilarda ikkalasi ham o'chiq (profilda o'zi yoqadi).
    op.execute(sa.text("UPDATE users SET show_stats = :t").bindparams(t=True))


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('show_finance')
        batch_op.drop_column('show_stats')
