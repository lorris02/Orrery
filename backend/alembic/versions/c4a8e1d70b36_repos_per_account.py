"""repos per account

Revision ID: c4a8e1d70b36
Revises: b7d1e5a2c840
Create Date: 2026-12-27 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4a8e1d70b36"
down_revision: str | Sequence[str] | None = "b7d1e5a2c840"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "repos", sa.Column("is_listed", sa.Boolean(), server_default=sa.true(), nullable=False)
    )
    op.create_unique_constraint(
        op.f("uq_repos_github_account_id"), "repos", ["github_account_id", "github_repo_id"]
    )
    op.drop_constraint(op.f("uq_repos_github_repo_id"), "repos", type_="unique")


def downgrade() -> None:
    # Fails on purpose if two accounts have the same repo, because one history would be lost.
    op.create_unique_constraint(op.f("uq_repos_github_repo_id"), "repos", ["github_repo_id"])
    op.drop_constraint(op.f("uq_repos_github_account_id"), "repos", type_="unique")
    op.drop_column("repos", "is_listed")
