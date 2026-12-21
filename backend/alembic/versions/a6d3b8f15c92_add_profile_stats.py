"""add profile stats

Revision ID: a6d3b8f15c92
Revises: e2f7a90c4b15
Create Date: 2026-12-21 13:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a6d3b8f15c92"
down_revision: str | Sequence[str] | None = "e2f7a90c4b15"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("github_accounts", sa.Column("following", sa.Integer(), nullable=True))
    op.add_column("github_accounts", sa.Column("public_repos", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("github_accounts", "public_repos")
    op.drop_column("github_accounts", "following")
