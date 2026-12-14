"""add charged_amount and currency columns to payments

Revision ID: 7fa619c4bc84
Revises: 94cab51c1309
Create Date: 2026-12-14 16:10:45.950468

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7fa619c4bc84'
down_revision: Union[str, Sequence[str], None] = '94cab51c1309'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('payments', sa.Column('charged_amount', sa.Numeric(precision=14, scale=0), nullable=True))
    op.add_column('payments', sa.Column('charged_currency', sa.String(length=3), nullable=True))
    op.add_column('payments', sa.Column('exchange_rate', sa.Numeric(precision=18, scale=6), nullable=True))
    op.add_column('payments', sa.Column('exchange_rate_date', sa.Date(), nullable=True))
    op.add_column('payments', sa.Column('exchange_rate_source', sa.String(length=100), nullable=True))
    op.add_column('payments', sa.Column('order_id', sa.String(length=200), nullable=True))
    op.add_column('payments', sa.Column('checkout_url', sa.String(length=1000), nullable=True))

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('payments', 'checkout_url')
    op.drop_column('payments', 'order_id')
    op.drop_column('payments', 'exchange_rate_source')
    op.drop_column('payments', 'exchange_rate_date')
    op.drop_column('payments', 'exchange_rate')
    op.drop_column('payments', 'charged_currency')
    op.drop_column('payments', 'charged_amount')
