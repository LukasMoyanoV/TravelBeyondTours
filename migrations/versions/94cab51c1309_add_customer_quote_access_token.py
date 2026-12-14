"""add customer quote access token

Revision ID: 94cab51c1309
Revises: f768d1c5e46e
Create Date: 2026-12-10 17:36:53.371154

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '94cab51c1309'
down_revision: Union[str, Sequence[str], None] = 'f6a2b8c91d34'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_payment_uniques = {
        u["name"] for u in inspector.get_unique_constraints("payments") if u.get("name")
    }
    if "uq_payments_quote_id" not in existing_payment_uniques:
        op.create_unique_constraint(
            "uq_payments_quote_id",
            "payments",
            ["quote_id"],
        )

    existing_tr_columns = {
        c["name"] for c in inspector.get_columns("travel_requests")
    }
    if "customer_access_token_hash" not in existing_tr_columns:
        op.add_column(
            "travel_requests",
            sa.Column(
                "customer_access_token_hash",
                sa.String(length=64),
                nullable=True,
            ),
        )

    existing_tr_uniques = {
        u["name"] for u in inspector.get_unique_constraints("travel_requests") if u.get("name")
    }
    if "uq_travel_requests_customer_access_token_hash" not in existing_tr_uniques:
        op.create_unique_constraint(
            "uq_travel_requests_customer_access_token_hash",
            "travel_requests",
            ["customer_access_token_hash"],
        )


def downgrade() -> None:
    op.drop_constraint(
        "uq_travel_requests_customer_access_token_hash",
        "travel_requests",
        type_="unique",
    )

    op.drop_column(
        "travel_requests",
        "customer_access_token_hash",
    )

    op.drop_constraint(
        "uq_payments_quote_id",
        "payments",
        type_="unique",
    )