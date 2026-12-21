import pytest
from fastapi.testclient import TestClient

from tests.helpers import log_in


def test_new_user_follows_the_system(client: TestClient, logged_in: str) -> None:
    me = client.get("/auth/me").json()
    assert (me["theme"], me["accent"]) == ("system", "apricot")


def test_choice_is_there_after_the_next_login(client: TestClient, logged_in: str) -> None:
    changed = client.patch("/settings/appearance", json={"theme": "light", "accent": "blue"})
    assert changed.status_code == 200
    client.post("/auth/logout")
    log_in(client, logged_in)
    me = client.get("/auth/me").json()
    assert (me["theme"], me["accent"]) == ("light", "blue")


def test_one_change_keeps_the_other(client: TestClient, logged_in: str) -> None:
    client.patch("/settings/appearance", json={"accent": "violet"})
    changed = client.patch("/settings/appearance", json={"theme": "dark"}).json()
    assert changed == {"theme": "dark", "accent": "violet"}


@pytest.mark.parametrize("body", [{"theme": "pink"}, {"accent": "red"}, {"email_verified": True}])
def test_unknown_values_are_refused(
    client: TestClient, logged_in: str, body: dict[str, object]
) -> None:
    assert client.patch("/settings/appearance", json=body).status_code == 422


def test_needs_login(client: TestClient) -> None:
    assert client.patch("/settings/appearance", json={"theme": "dark"}).status_code == 401
