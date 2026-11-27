"""Align PostgreSQL string field lengths with request validation.

Revision ID: c4f81a2d0b93
Revises: 91f26a0c4d7b
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4f81a2d0b93"
down_revision: Union[str, Sequence[str], None] = "91f26a0c4d7b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "customers",
        "name",
        existing_type=sa.String(length=150),
        type_=sa.String(length=201),
        existing_nullable=False,
    )
    op.alter_column(
        "customers",
        "email",
        existing_type=sa.String(length=200),
        type_=sa.String(length=254),
        existing_nullable=False,
    )
    op.alter_column(
        "customers",
        "country",
        existing_type=sa.String(length=100),
        type_=sa.String(length=150),
        existing_nullable=True,
    )
    op.alter_column(
        "travel_requests",
        "destination",
        existing_type=sa.String(length=150),
        type_=sa.String(length=500),
        existing_nullable=False,
    )
    op.alter_column(
        "travel_requests",
        "travel_style",
        existing_type=sa.String(length=100),
        type_=sa.String(length=500),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "travel_requests",
        "travel_style",
        existing_type=sa.String(length=500),
        type_=sa.String(length=100),
        existing_nullable=False,
    )
    op.alter_column(
        "travel_requests",
        "destination",
        existing_type=sa.String(length=500),
        type_=sa.String(length=150),
        existing_nullable=False,
    )
    op.alter_column(
        "customers",
        "country",
        existing_type=sa.String(length=150),
        type_=sa.String(length=100),
        existing_nullable=True,
    )
    op.alter_column(
        "customers",
        "email",
        existing_type=sa.String(length=254),
        type_=sa.String(length=200),
        existing_nullable=False,
    )
    op.alter_column(
        "customers",
        "name",
        existing_type=sa.String(length=201),
        type_=sa.String(length=150),
        existing_nullable=False,
    )
