from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.body_limit import MAX_BODY_BYTES
from app.config import Settings, settings
from tests.fake_github import FakeGithub, connect
from tests.helpers import PASSWORD

BROKEN = '"\\ud800abcdefghijkl"'


@pytest.mark.parametrize("path", ["", "/traffic", "/stars/history"])
def test_repo_id_that_does_not_fit_the_database(
    client: TestClient, logged_in: str, path: str
) -> None:
    assert client.get(f"/repos/2147483648{path}").status_code == 422
    assert client.get(f"/repos/2147483647{path}").status_code == 404


def test_notification_id_that_does_not_fit_the_database(client: TestClient, logged_in: str) -> None:
    assert client.patch("/notifications/2147483648").status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/auth/login", '{"email": "a@example.com", "password": %s}'),
        ("POST", "/auth/signup", '{"email": "a@example.com", "password": %s}'),
        ("POST", "/account/email", '{"email": "a@example.com", "password": %s}'),
        (
            "POST",
            "/account/password",
            '{"current_password": "fake-test-password", "new_password": %s}',
        ),
        ("DELETE", "/account", '{"password": %s}'),
    ],
)
def test_password_with_half_a_character(
    client: TestClient, logged_in: str, method: str, path: str, body: str
) -> None:
    headers = {"content-type": "application/json"}
    response = client.request(method, path, content=body % BROKEN, headers=headers)

    assert response.status_code == 422


def test_large_request_is_refused(client: TestClient) -> None:
    body = {"email": "a@example.com", "password": "x" * MAX_BODY_BYTES}

    assert client.post("/auth/login", json=body).status_code == 413


def test_large_request_without_a_length_is_refused_early(client: TestClient) -> None:
    sent = 0

    def chunks() -> Iterator[bytes]:
        nonlocal sent
        for _ in range(1000):
            sent += 1
            yield b"x" * 10_000

    response = client.post("/auth/login", content=chunks())

    assert response.status_code == 413
    assert "access-control-allow-origin" not in response.headers


def test_refusal_can_be_read_by_the_site(client: TestClient) -> None:
    headers = {"origin": settings.frontend_url}
    response = client.post("/auth/login", content=b"x" * (MAX_BODY_BYTES + 1), headers=headers)

    assert response.headers["access-control-allow-origin"] == settings.frontend_url


def test_normal_request_without_a_length_works(client: TestClient, logged_in: str) -> None:
    body = f'{{"email": "{logged_in}", "password": "{PASSWORD}"}}'.encode()
    headers = {"content-type": "application/json"}

    assert client.post("/auth/login", content=iter([body]), headers=headers).status_code == 200


def test_refresh_result_stays_with_the_user(
    client: TestClient, github: FakeGithub, logged_in: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    connect(client)
    github.api_status = 500
    client.post("/repos/import")
    assert client.get("/repos").json()["import_status"] == "failed"
    keys: list[str] = []

    def get(key: str) -> None:
        keys.append(key)

    monkeypatch.setattr("app.services.repos.redis_client.get", get)
    client.get("/repos/import")

    assert keys and not any(logged_in in key for key in keys)


def test_slash_after_the_site_address_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRONTEND_URL", "https://example.com/")

    assert Settings().frontend_url == "https://example.com"
