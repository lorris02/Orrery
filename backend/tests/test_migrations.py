from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, inspect, text
from sqlalchemy.exc import IntegrityError

from app.db import engine

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def migrated() -> Iterator[Connection]:
    # Postgres DDL is transactional, so the rollback removes the schema and leaves dev data alone.
    schema = f"test_{uuid4().hex}"
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text(f"CREATE SCHEMA {schema}"))
            connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            config = Config(str(BACKEND_DIR / "alembic.ini"))
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            yield connection
        finally:
            transaction.rollback()


def test_upgrade_head_creates_users(migrated: Connection) -> None:
    schema = migrated.scalar(text("SELECT current_schema()"))
    columns = {c["name"]: c for c in inspect(migrated).get_columns("users", schema=schema)}

    assert set(columns) == {
        "id",
        "email",
        "password_hash",
        "google_id",
        "email_verified",
        "totp_secret",
        "created_at",
    }
    nullable = {name for name, column in columns.items() if column["nullable"]}
    assert nullable == {"password_hash", "google_id", "totp_secret"}


def test_new_user_gets_defaults(migrated: Connection) -> None:
    row = migrated.execute(
        text(
            "INSERT INTO users (email) VALUES ('a@example.com') "
            "RETURNING id, email_verified, created_at"
        )
    ).one()

    assert row.id is not None
    assert row.email_verified is False
    assert row.created_at.tzinfo is not None


@pytest.mark.parametrize("column", ["email", "google_id"])
def test_unique_columns_reject_duplicates(migrated: Connection, column: str) -> None:
    first = {"email": "a@example.com", "google_id": "google-1"}
    second = {"email": "b@example.com", "google_id": "google-2", column: first[column]}
    insert = text("INSERT INTO users (email, google_id) VALUES (:email, :google_id)")
    migrated.execute(insert, first)

    with pytest.raises(IntegrityError), migrated.begin_nested():
        migrated.execute(insert, second)
