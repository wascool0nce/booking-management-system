"""Срок подтверждения брони и уведомление

Идентификатор миграции: b49f72a6dc51
Предыдущая миграция: 0a055e43b7d4
Дата создания: 2026-12-13 16:53:35.591320

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Идентификаторы миграций для Alembic.
revision: str = 'b49f72a6dc51'
down_revision: Union[str, Sequence[str], None] = '0a055e43b7d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Применить изменения схемы."""
    op.add_column('bookings', sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('bookings', sa.Column('notification', sa.String(), nullable=True))

    # Даём ранее созданным броням полный срок на подтверждение.
    op.execute("""
        UPDATE bookings
        SET expires_at = CURRENT_TIMESTAMP + INTERVAL '30 minutes'
        WHERE NOT is_confirmed
    """)


def downgrade() -> None:
    """Отменить изменения схемы."""
    op.drop_column('bookings', 'notification')
    op.drop_column('bookings', 'expires_at')
