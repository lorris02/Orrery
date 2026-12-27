import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import User
from tests.helpers import Delivered

PASSWORD = "fake-test-password"


def test_signup_stores_argon2_hash(client: TestClient, db: Session) -> None:
    response = client.post("/auth/signup", json={"email": "new@example.com", "password": PASSWORD})

    assert response.status_code == 201
    user = db.scalars(select(User)).one()
    assert user.email == "new@example.com"
    assert user.email_verified is False
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(PASSWORD, user.password_hash)


def test_signup_response_has_no_password_data(client: TestClient) -> None:
    response = client.post("/auth/signup", json={"email": "new@example.com", "password": PASSWORD})

    assert set(response.json()) == {
        "id",
        "email",
        "email_verified",
        "theme",
        "accent",
        "created_at",
    }


def test_signup_rejects_existing_email_in_any_case(client: TestClient, db: Session) -> None:
    first = client.post("/auth/signup", json={"email": "new@example.com", "password": PASSWORD})
    second = client.post("/auth/signup", json={"email": "New@Example.com", "password": PASSWORD})

    assert first.status_code == 201
    assert second.status_code == 409
    assert db.scalar(select(func.count()).select_from(User)) == 1


@pytest.mark.parametrize(
    "body",
    [
        {"email": "not-an-email", "password": PASSWORD},
        {"email": "new@example.com", "password": "q7Zp"},
        {"email": "new@example.com", "password": "x" * 129},
        {"password": PASSWORD},
    ],
)
def test_signup_rejects_invalid_input_without_echoing_it(
    client: TestClient, db: Session, body: dict[str, str]
) -> None:
    response = client.post("/auth/signup", json=body)

    assert response.status_code == 422
    assert all("input" not in error for error in response.json()["detail"])
    assert body["password"] not in response.text
    assert db.scalar(select(func.count()).select_from(User)) == 0


@pytest.mark.parametrize("name", ["=?utf-8?q?=0a1?=", "=?utf-8?b?!?=", "=?utf-8?q?bob?="])
def test_signup_refuses_an_address_that_email_would_decode(
    client: TestClient, delivered: Delivered, name: str
) -> None:
    body = {"email": f"{name}@example.com", "password": PASSWORD}

    assert client.post("/auth/signup", json=body).status_code == 422
    assert delivered == []
