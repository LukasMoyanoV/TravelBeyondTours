"""Use fixed-precision numeric types for monetary values.

Revision ID: 91f26a0c4d7b
Revises: b634e5169822
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "91f26a0c4d7b"
down_revision: Union[str, Sequence[str], None] = "b634e5169822"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "tariff_cards",
        "net_rate",
        existing_type=sa.Float(),
        type_=sa.Numeric(14, 2),
        existing_nullable=False,
    )
    op.alter_column(
        "tariff_cards",
        "public_rate",
        existing_type=sa.Float(),
        type_=sa.Numeric(14, 2),
        existing_nullable=False,
    )
    op.alter_column(
        "tariff_cards",
        "tax_rate",
        existing_type=sa.Float(),
        type_=sa.Numeric(9, 6),
        existing_nullable=False,
    )
    op.alter_column(
        "tours",
        "base_price",
        existing_type=sa.Float(),
        type_=sa.Numeric(14, 2),
        existing_nullable=False,
    )
    for column_name in ("base_cost", "taxes", "margin", "total"):
        op.alter_column(
            "quotes",
            column_name,
            existing_type=sa.Float(),
            type_=sa.Numeric(14, 2),
            existing_nullable=False,
        )
    for column_name in ("previous_total", "new_total"):
        op.alter_column(
            "quote_adjustments",
            column_name,
            existing_type=sa.Float(),
            type_=sa.Numeric(14, 2),
            existing_nullable=False,
        )
    op.alter_column(
        "payments",
        "amount",
        existing_type=sa.Float(),
        type_=sa.Numeric(14, 2),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "payments",
        "amount",
        existing_type=sa.Numeric(14, 2),
        type_=sa.Float(),
        existing_nullable=False,
    )
    for column_name in ("new_total", "previous_total"):
        op.alter_column(
            "quote_adjustments",
            column_name,
            existing_type=sa.Numeric(14, 2),
            type_=sa.Float(),
            existing_nullable=False,
        )
    for column_name in ("total", "margin", "taxes", "base_cost"):
        op.alter_column(
            "quotes",
            column_name,
            existing_type=sa.Numeric(14, 2),
            type_=sa.Float(),
            existing_nullable=False,
        )
    op.alter_column(
        "tours",
        "base_price",
        existing_type=sa.Numeric(14, 2),
        type_=sa.Float(),
        existing_nullable=False,
    )
    op.alter_column(
        "tariff_cards",
        "tax_rate",
        existing_type=sa.Numeric(9, 6),
        type_=sa.Float(),
        existing_nullable=False,
    )
    op.alter_column(
        "tariff_cards",
        "public_rate",
        existing_type=sa.Numeric(14, 2),
        type_=sa.Float(),
        existing_nullable=False,
    )
    op.alter_column(
        "tariff_cards",
        "net_rate",
        existing_type=sa.Numeric(14, 2),
        type_=sa.Float(),
        existing_nullable=False,
    )
