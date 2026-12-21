import re

from fastapi.testclient import TestClient
from httpx2 import Response

Outbox = list[tuple[str, str, str]]
PASSWORD = "fake-test-password"


def last_code(outbox: Outbox) -> str:
    match = re.search(r"\b\d{6}\b", outbox[-1][2])
    assert match is not None
    return match.group()


def sign_up(client: TestClient, outbox: Outbox, email: str) -> str:
    response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    return last_code(outbox)


def verify(client: TestClient, email: str, code: str) -> Response:
    return client.post("/auth/verify-email", json={"email": email, "code": code})


def log_in(client: TestClient, email: str, password: str = PASSWORD) -> Response:
    return client.post("/auth/login", json={"email": email, "password": password})
