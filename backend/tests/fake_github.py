from urllib.parse import parse_qs
from zlib import crc32

import httpx2
from fastapi.testclient import TestClient

from app.config import settings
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
        self.login = "octo-test"
        self.profile: dict[str, object] = {}
        self.followers: list[str] = []
        self.followers_status = 200
        self.follower_ids: dict[str, int] = {}
        self.follower_total: int | None = None
        # People GitHub's list leaves out although they still follow.
        self.left_out: set[str] = set()
        self.revoked = False
        self.remaining = 4999
        self.traffic: dict[str, object] = {}
        self.traffic_status: dict[str, int] = {}
        self.limit_headers: dict[str, str] = {}
        self.installation: int | None = None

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
        if self.revoked or request.headers["authorization"] != f"Bearer {self.valid_token}":
            return httpx2.Response(401, json={})
        if self.limit_headers:
            return httpx2.Response(403, json={}, headers=self.limit_headers)
        path = request.url.path
        if path == "/user":
            total = len(self.followers) if self.follower_total is None else self.follower_total
            return httpx2.Response(
                200,
                json={
                    "id": self.user_id,
                    "login": self.login,
                    "followers": total,
                    "following": 0,
                    "public_repos": len(self.repos),
                }
                | self.profile,
            )
        if self.api_status != 200:
            return httpx2.Response(self.api_status, json={})
        if path == "/user/installations":
            # Someone who works in an organization also sees its installations.
            found = [{"id": 1, "account": {"id": 1}, "suspended_at": None}]
            if self.installation:
                mine = {"id": self.installation, "account": {"id": self.user_id}}
                found.append(mine | {"suspended_at": None})
            return httpx2.Response(200, json={"installations": found})
        if path == f"/users/{self.login}/repos":
            return self.page(request, self.repos)
        if path == f"/users/{self.login}/followers":
            if self.followers_status != 200:
                return httpx2.Response(self.followers_status, json={})
            return self.page(
                request,
                [
                    {"login": login, "id": self.follower_ids.get(login, crc32(login.encode()))}
                    for login in self.followers
                ],
            )
        if path.endswith(f"/following/{self.login}"):
            return httpx2.Response(204 if path.split("/")[2] in self.left_out else 404)
        if "/traffic/" in path:
            repo, _, kind = path.removeprefix(f"/repos/{self.login}/").partition("/traffic/")
            empty: object = [] if kind == "popular/referrers" else {kind: []}
            return httpx2.Response(
                self.traffic_status.get(repo, 200),
                json=self.traffic.get(f"{repo}/{kind}", empty),
                headers={"x-ratelimit-remaining": str(self.remaining)},
            )
        name = path.removeprefix(f"/repos/{self.login}/").removesuffix("/readme")
        if self.readme_status != 200:
            return httpx2.Response(self.readme_status, json={})
        if name in self.readmes:
            assert request.headers["accept"] == "application/vnd.github.html+json"
            return httpx2.Response(200, text=self.readmes[name])
        return httpx2.Response(404, json={})

    def page(self, request: httpx2.Request, items: list[dict[str, object]]) -> httpx2.Response:
        page, size = int(request.url.params["page"]), int(request.url.params["per_page"])
        return httpx2.Response(
            200,
            json=items[(page - 1) * size : page * size],
            headers={"x-ratelimit-remaining": str(self.remaining)},
        )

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
    connected = f"{settings.frontend_url}/?github=connected"
    assert finish(client, code="fake-code", state=start(client)) == connected
