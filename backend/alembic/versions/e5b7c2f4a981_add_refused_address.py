"""add refused address

Revision ID: e5b7c2f4a981
Revises: c4a8e1d70b36
Create Date: 2026-12-27 14:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5b7c2f4a981"
down_revision: str | Sequence[str] | None = "c4a8e1d70b36"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "notification_settings", sa.Column("refused_address", sa.String(length=320), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("notification_settings", "refused_address")
