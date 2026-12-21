"""add repo pushed at

Revision ID: e2f7a90c4b15
Revises: d8b4c2e6a917
Create Date: 2026-12-21 18:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e2f7a90c4b15"
down_revision: str | Sequence[str] | None = "d8b4c2e6a917"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("repos", sa.Column("pushed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("repos", "pushed_at")
