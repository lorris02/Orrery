from urllib.parse import parse_qs

import httpx2
from fastapi.testclient import TestClient

from tests.helpers import finish, start

README = "<h1>Hello</h1>"


def repo_json(repo_id: int, name: str, **changes: object) -> dict[str, object]:
    return {
        "id": repo_id,
        "name": name,
        "private": False,
        "description": f"About {name}",
        "language": "Python",
        "stargazers_count": repo_id,
        "forks_count": 2,
    } | changes


class FakeGithub:
    def __init__(self) -> None:
        self.user_id = 5_000_000_000
        self.repos = [
            repo_json(1, "small"),
            repo_json(9_000_000_000, "popular", stargazers_count=40),
        ]
        self.readmes = {"popular": README}
        self.requests: list[httpx2.Request] = []
        self.valid_token = "fake-access-1"
        self.refresh_works = True
        self.api_status = 200
        self.readme_status = 200
        self.revoke_status = 204

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if request.url.host == "github.com":
            form = parse_qs(request.content.decode())
            if form.get("grant_type") == ["refresh_token"]:
                if not self.refresh_works:
                    return httpx2.Response(200, json={"error": "bad_refresh_token"})
                assert form["refresh_token"] == ["fake-refresh-1"]
                self.valid_token = "fake-access-2"
                return self.tokens("2")
            return self.tokens("1")

        if request.method == "DELETE":
            return httpx2.Response(self.revoke_status)
        if request.headers["authorization"] != f"Bearer {self.valid_token}":
            return httpx2.Response(401, json={})
        path = request.url.path
        if path == "/user":
            return httpx2.Response(200, json={"id": self.user_id, "login": "octo-test"})
        if self.api_status != 200:
            return httpx2.Response(self.api_status, json={})
        if path == "/users/octo-test/repos":
            page, size = int(request.url.params["page"]), int(request.url.params["per_page"])
            return httpx2.Response(200, json=self.repos[(page - 1) * size : page * size])
        name = path.removeprefix("/repos/octo-test/").removesuffix("/readme")
        if self.readme_status != 200:
            return httpx2.Response(self.readme_status, json={})
        if name in self.readmes:
            assert request.headers["accept"] == "application/vnd.github.html+json"
            return httpx2.Response(200, text=self.readmes[name])
        return httpx2.Response(404, json={})

    def tokens(self, number: str) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={
                "access_token": f"fake-access-{number}",
                "refresh_token": f"fake-refresh-{number}",
                "expires_in": 28800,
            },
        )


def connect(client: TestClient) -> None:
    assert finish(client, code="fake-code", state=start(client)).endswith("github=connected")
