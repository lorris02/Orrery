import hashlib
from collections.abc import Callable

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.services import breaches
from tests.helpers import PASSWORD, Outbox, last_code, log_in, sign_up, verify

LEAKED = "fake-leaked-password"
Requests = list[httpx2.Request]


def digest(password: str) -> str:
    return hashlib.sha1(password.encode()).hexdigest().upper()


def use(
    monkeypatch: pytest.MonkeyPatch, answer: Callable[[httpx2.Request], httpx2.Response]
) -> None:
    transport = httpx2.MockTransport(answer)
    monkeypatch.setattr(breaches, "new_client", lambda: httpx2.Client(transport=transport))


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> Requests:
    seen: Requests = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        # Rows with a count of 0 are padding, not leaks.
        return httpx2.Response(200, text=f"{digest(LEAKED)[5:]}:42\r\n{digest(PASSWORD)[5:]}:0\r\n")

    use(monkeypatch, answer)
    return seen


def test_leaked_password_is_refused_at_sign_up(
    client: TestClient, asked: Requests, email: str
) -> None:
    refused = client.post("/auth/signup", json={"email": email, "password": LEAKED})

    assert refused.status_code == 422
    assert refused.json()["detail"][0]["type"] == "leaked_password"
    assert LEAKED not in refused.text


def test_only_five_characters_of_the_hash_are_sent(
    client: TestClient, asked: Requests, outbox: Outbox, email: str
) -> None:
    sign_up(client, outbox, email)

    assert asked[0].url.path == f"/range/{digest(PASSWORD)[:5]}"


def test_leaked_password_is_refused_when_changing_it(
    client: TestClient, asked: Requests, logged_in: str
) -> None:
    body = {"current_password": PASSWORD, "new_password": LEAKED}

    assert client.post("/account/password", json=body).status_code == 422
    assert log_in(client, logged_in).status_code == 200


def test_leaked_password_keeps_the_reset_code(
    client: TestClient, asked: Requests, outbox: Outbox, email: str
) -> None:
    verify(client, email, sign_up(client, outbox, email))
    client.post("/auth/password-reset", json={"email": email})
    body = {"email": email, "code": last_code(outbox), "password": LEAKED}
    for _ in range(6):
        assert client.post("/auth/password-reset/confirm", json=body).status_code == 422

    body["password"] = "another-fake-password"
    assert client.post("/auth/password-reset/confirm", json=body).status_code == 204


@pytest.mark.parametrize("problem", ["unreachable", "error"])
def test_outage_does_not_stop_sign_up(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, outbox: Outbox, email: str, problem: str
) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if problem == "unreachable":
            raise httpx2.ConnectError("unreachable")
        return httpx2.Response(503)

    use(monkeypatch, answer)

    sign_up(client, outbox, email)


def test_eleven_characters_are_too_short(client: TestClient, email: str) -> None:
    short = client.post("/auth/signup", json={"email": email, "password": "fake-passwd"})

    assert short.status_code == 422
