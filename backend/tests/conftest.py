from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text
from sqlalchemy.orm import Session

from app.db import engine, get_db
from app.main import app
from tests.helpers import Outbox, log_in, sign_up, verify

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


@pytest.fixture
def db(migrated: Connection) -> Iterator[Session]:
    # Savepoints let the app commit without ending the outer test transaction.
    with Session(migrated, join_transaction_mode="create_savepoint") as session:
        yield session


@pytest.fixture(autouse=True)
def outbox(monkeypatch: pytest.MonkeyPatch) -> Outbox:
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        "app.services.auth.send_email", lambda to, subject, body: sent.append((to, subject, body))
    )
    return sent


@pytest.fixture
def email() -> str:
    # Attempt counters live in the dev Redis, so each test uses its own address.
    return f"{uuid4().hex}@example.com"


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app, base_url="https://testserver")
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def logged_in(client: TestClient, outbox: Outbox, email: str) -> str:
    verify(client, email, sign_up(client, outbox, email))
    assert log_in(client, email).status_code == 200
    return email
