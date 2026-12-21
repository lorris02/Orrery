import re
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from httpx2 import Response

Outbox = list[tuple[str, str, str]]
Delivered = list[tuple[str, ...]]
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


def start(client: TestClient) -> str:
    response = client.get("/github/connect", follow_redirects=False)
    assert response.status_code == 303
    return parse_qs(urlparse(response.headers["location"]).query)["state"][0]


def finish(client: TestClient, **params: str) -> str:
    response = client.get("/github/callback", params=params, follow_redirects=False)
    assert response.status_code == 303
    return response.headers["location"]
