##editado
"""Add Mercado Pago fields to payments."""

from alembic import op
import sqlalchemy as sa

revision = "f6a2b8c91d34"
down_revision = "e27c69c5a410"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column(
            "currency",
            sa.String(length=3),
            nullable=False,
            server_default="CLP",
        ),
    )

    op.add_column(
        "payments",
        sa.Column(
            "environment",
            sa.String(length=20),
            nullable=False,
            server_default="sandbox",
        ),
    )

    op.add_column(
        "payments",
        sa.Column("preference_id", sa.String(length=200), nullable=True),
    )

    op.add_column(
        "payments",
        sa.Column("status_detail", sa.String(length=200), nullable=True),
    )

    op.add_column(
        "payments",
        sa.Column("payment_method", sa.String(length=100), nullable=True),
    )

    op.add_column(
        "payments",
        sa.Column("init_point", sa.String(length=1000), nullable=True),
    )

    op.add_column(
        "payments",
        sa.Column("sandbox_init_point", sa.String(length=1000), nullable=True),
    )

    op.add_column(
        "payments",
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.alter_column(
        "payments",
        "currency",
        server_default=None,
    )

    op.alter_column(
        "payments",
        "environment",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_column("payments", "updated_at")
    op.drop_column("payments", "sandbox_init_point")
    op.drop_column("payments", "init_point")
    op.drop_column("payments", "payment_method")
    op.drop_column("payments", "status_detail")
    op.drop_column("payments", "preference_id")
    op.drop_column("payments", "environment")
    op.drop_column("payments", "currency")
