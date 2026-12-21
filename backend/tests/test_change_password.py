from fastapi.testclient import TestClient
from httpx2 import Response

from app.main import app
from tests.helpers import PASSWORD, log_in

NEW_PASSWORD = "new-fake-password"


def change(client: TestClient, current: str = PASSWORD, new: str = NEW_PASSWORD) -> Response:
    return client.post("/account/password", json={"current_password": current, "new_password": new})


def test_new_password_replaces_the_old_one(client: TestClient, logged_in: str) -> None:
    assert change(client).status_code == 204

    assert log_in(client, logged_in).status_code == 401
    assert log_in(client, logged_in, NEW_PASSWORD).status_code == 200


def test_this_session_stays_and_others_end(client: TestClient, logged_in: str) -> None:
    other = TestClient(app, base_url="https://testserver")
    assert log_in(other, logged_in).status_code == 200

    change(client)

    assert client.get("/auth/me").status_code == 200
    assert other.get("/auth/me").status_code == 401


def test_wrong_current_password_changes_nothing(client: TestClient, logged_in: str) -> None:
    assert change(client, "wrong-fake-password").status_code == 403
    assert log_in(client, logged_in).status_code == 200


def test_short_password_is_rejected(client: TestClient, logged_in: str) -> None:
    assert change(client, new="q7Zp").status_code == 422
    assert log_in(client, logged_in).status_code == 200


def test_attempts_are_limited_together_with_login(client: TestClient, logged_in: str) -> None:
    for _ in range(5):
        assert change(client, "wrong-fake-password").status_code == 403

    assert change(client).status_code == 429
    assert log_in(client, logged_in).status_code == 429


def test_login_is_required(client: TestClient) -> None:
    assert change(client).status_code == 401
