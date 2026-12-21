"""add appearance

Revision ID: c3e9a1f0b7d2
Revises: a11ef44b2abe
Create Date: 2026-12-21 14:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3e9a1f0b7d2"
down_revision: str | Sequence[str] | None = "a11ef44b2abe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("theme", sa.String(length=10), server_default="system", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("accent", sa.String(length=10), server_default="apricot", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_users_theme"), "users", "theme IN ('light', 'dark', 'system')"
    )
    op.create_check_constraint(
        op.f("ck_users_accent"), "users", "accent IN ('apricot', 'blue', 'violet', 'graphite')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_accent"), "users")
    op.drop_constraint(op.f("ck_users_theme"), "users")
    op.drop_column("users", "accent")
    op.drop_column("users", "theme")
