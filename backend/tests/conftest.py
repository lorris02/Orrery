from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import httpx2
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import Connection, select, text
from sqlalchemy.orm import Session

from app import jobs
from app.db import engine, get_db
from app.main import app
from app.models import User
from app.redis_client import redis_client
from app.services import emails, repos
from app.services import github as github_service
from tests.fake_github import FakeGithub
from tests.helpers import Delivered, Outbox, log_in, sign_up, verify

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    # Full-strength Argon2 is slow on purpose, and almost every test signs up and logs in.
    hasher = PasswordHash([Argon2Hasher(time_cost=1, memory_cost=8, parallelism=1)])
    monkeypatch.setattr("app.security._password_hash", hasher)
    monkeypatch.setattr("app.security._dummy_hash", hasher.hash("fake-dummy-password"))


@pytest.fixture(autouse=True)
def no_leaked_passwords(monkeypatch: pytest.MonkeyPatch) -> None:
    # Tests never ask the real service. test_breaches.py puts its own answers here.
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, text=""))
    monkeypatch.setattr(
        "app.services.breaches.new_client", lambda: httpx2.Client(transport=transport)
    )


@pytest.fixture(scope="session")
def migrated_connection() -> Iterator[Connection]:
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
def migrated(migrated_connection: Connection) -> Iterator[Connection]:
    # Each test runs in its own savepoint, so nothing it saves reaches the next one.
    savepoint = migrated_connection.begin_nested()
    try:
        yield migrated_connection
    finally:
        savepoint.rollback()


@pytest.fixture
def db(migrated: Connection) -> Iterator[Session]:
    # Savepoints let the app commit without ending the outer test transaction.
    with Session(
        migrated, expire_on_commit=False, join_transaction_mode="create_savepoint"
    ) as session:
        yield session


@pytest.fixture(autouse=True)
def outbox(monkeypatch: pytest.MonkeyPatch) -> Outbox:
    written: list[tuple[str, str, str]] = []
    real_add = emails.add

    def add(
        db: Session,
        user_id: int,
        kind: str,
        subject: str,
        body: str,
        covers_from: datetime | None = None,
        to_address: str | None = None,
    ) -> None:
        real_add(db, user_id, kind, subject, body, covers_from, to_address)
        to = to_address or db.scalars(select(User.email).where(User.id == user_id)).one()
        written.append((to, subject, body))

    monkeypatch.setattr(emails, "add", add)
    return written


@pytest.fixture(autouse=True)
def delivered(monkeypatch: pytest.MonkeyPatch) -> Delivered:
    sent: Delivered = []
    monkeypatch.setattr(emails, "send_email", lambda *args: sent.append(args))
    return sent


@pytest.fixture(autouse=True)
def own_keys(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # User ids start at 1 in every test run, and all runs share one Redis.
    prefix = f"test:{uuid4().hex}"
    monkeypatch.setattr(emails, "QUOTA_KEY", f"{prefix}:quota")
    monkeypatch.setattr(repos, "STATUS_KEY", f"{prefix}:import")
    monkeypatch.setattr(github_service, "OFFER_KEY", f"{prefix}:move")
    yield
    redis_client.delete(f"{prefix}:quota")


@pytest.fixture(autouse=True)
def queued(monkeypatch: pytest.MonkeyPatch) -> list[float | None]:
    # The dev worker listens on the same Redis, so tests must never queue real jobs.
    waits: list[float | None] = []
    monkeypatch.setattr(jobs, "PLANNED_KEY", f"test:{uuid4().hex}")
    monkeypatch.setattr(jobs, "PLANNED_SPARE_SECONDS", 1)
    monkeypatch.setattr(
        jobs.run_due_work, "apply_async", lambda countdown=None: waits.append(countdown)
    )
    return waits


@pytest.fixture
def job_session(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    monkeypatch.setattr("app.services.emails.SessionLocal", test_session)
    monkeypatch.setattr("app.services.work.SessionLocal", test_session)


@pytest.fixture
def email() -> str:
    # Attempt counters live in the dev Redis, so each test uses its own address.
    return f"{uuid4().hex}@example.com"


@pytest.fixture
def client(db: Session, job_session: None) -> Iterator[TestClient]:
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


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch, db: Session) -> FakeGithub:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    fake = FakeGithub()
    monkeypatch.setattr(
        "app.services.github.new_client",
        lambda: httpx2.Client(transport=httpx2.MockTransport(fake)),
    )
    monkeypatch.setattr("app.services.repos.SessionLocal", test_session)
    return fake
