"""add traffic read at

Revision ID: b7d1e5a2c840
Revises: a6d3b8f15c92
Create Date: 2026-12-24 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7d1e5a2c840"
down_revision: str | Sequence[str] | None = "a6d3b8f15c92"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "github_accounts", sa.Column("traffic_read_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("github_accounts", "traffic_read_at")
