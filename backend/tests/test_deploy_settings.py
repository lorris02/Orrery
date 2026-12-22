import ssl
from typing import Any
from uuid import uuid4

import pytest
from kombu.connection import Connection as BrokerConnection
from kombu.transport.redis import Channel
from redis import Redis
from sqlalchemy import Connection, text
from sqlalchemy.exc import ProgrammingError

from app.config import Settings
from tests.conftest import BACKEND_DIR

REQUIRED = {
    "jwt_secret": "fake-jwt-secret-that-is-long-enough-for-tests",
    "encryption_key": "fake-key",
    "github_client_id": "fake-id",
    "github_client_secret": "fake-secret",
}
UPSTASH = "rediss://default:fake-password@example.upstash.io:6379"


def make_settings(**values: str) -> Settings:
    base = {"database_url": "postgresql://app@db/tracker", "redis_url": "redis://127.0.0.1:6380/0"}
    # model_validate skips .env, so only these values count.
    return Settings.model_validate({**REQUIRED, **base, **values})


# kombu has no types, so its calls go through Any.
new_broker: Any = BrokerConnection
connparams: Any = Channel._connparams


def broker_cert_check(url: str) -> object:
    transport = new_broker(url).transport
    channel = object.__new__(transport.Channel)
    channel.connection = transport
    for name in ("socket_timeout", "socket_connect_timeout", "socket_keepalive"):
        setattr(channel, name, None)
    for name in ("socket_keepalive_options", "health_check_interval", "retry_on_timeout"):
        setattr(channel, name, None)
    channel.global_keyprefix = channel.client_name = None
    channel.max_connections = 10
    return connparams(channel).get("ssl_cert_reqs")


def test_hosted_redis_checks_the_certificate() -> None:
    url = make_settings(redis_url=UPSTASH).redis_url

    assert broker_cert_check(UPSTASH) == ssl.CERT_NONE
    assert broker_cert_check(url) == ssl.CERT_REQUIRED
    assert Redis.from_url(url).connection_pool.connection_kwargs["ssl_cert_reqs"] == "required"


@pytest.mark.parametrize(
    "url",
    [
        "redis://127.0.0.1:6380/0",
        f"{UPSTASH}?ssl_cert_reqs=none",
        f"{UPSTASH}/0?ssl_cert_reqs=required&health=1",
    ],
)
def test_redis_url_is_kept_when_set(url: str) -> None:
    assert make_settings(redis_url=url).redis_url == url


def test_redis_url_keeps_other_options() -> None:
    url = make_settings(redis_url=f"{UPSTASH}/0?health=1").redis_url

    assert url == f"{UPSTASH}/0?health=1&ssl_cert_reqs=required"


def test_migrations_use_their_own_database_user() -> None:
    owner = "postgres://owner:fake@db/tracker"

    assert make_settings().migration_url == "postgresql+psycopg://app@db/tracker"
    assert make_settings(migration_database_url=owner).migration_url == (
        "postgresql+psycopg://owner:fake@db/tracker"
    )


@pytest.fixture
def app_role(migrated: Connection) -> str:
    role = f"tracker_app_{uuid4().hex[:8]}"
    script = (BACKEND_DIR.parent / "scripts" / "app_role.sql").read_text(encoding="utf-8")
    schema = migrated.scalar(text("SELECT current_schema()"))
    script = (
        script.replace("tracker_app", role)
        .replace("replace-with-a-long-random-password", "fake-test-password")
        .replace("SCHEMA public", f"SCHEMA {schema}")
    )
    migrated.exec_driver_sql(script)
    # Created after the script, like a table from a later migration.
    migrated.execute(text("CREATE TABLE later_table (id serial PRIMARY KEY, note text)"))
    return role


def as_role(migrated: Connection, role: str, statement: str) -> None:
    savepoint = migrated.begin_nested()
    try:
        migrated.execute(text(f'SET LOCAL ROLE "{role}"'))
        migrated.execute(text(statement))
    finally:
        savepoint.rollback()


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO users (email) VALUES ('a@example.com')",
        "UPDATE users SET theme = 'dark'",
        "DELETE FROM users",
        "SELECT count(*) FROM notifications",
        "INSERT INTO later_table (note) VALUES ('ok')",
    ],
)
def test_app_user_reads_and_writes_rows(
    migrated: Connection, app_role: str, statement: str
) -> None:
    as_role(migrated, app_role, statement)


@pytest.mark.parametrize(
    "statement",
    [
        "CREATE TABLE extra (id int)",
        "ALTER TABLE users ADD COLUMN extra int",
        "DROP TABLE users",
        "TRUNCATE users",
        "CREATE INDEX extra ON users (theme)",
    ],
)
def test_app_user_cant_change_tables(migrated: Connection, app_role: str, statement: str) -> None:
    with pytest.raises(ProgrammingError, match="permission denied|must be (the )?owner"):
        as_role(migrated, app_role, statement)
