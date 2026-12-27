from collections.abc import Iterator

from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient

from app.db import get_db
from app.deps import DbSession


def test_connection_is_given_back_before_background_work_starts() -> None:
    steps: list[str] = []
    app = FastAPI()

    def fake_db() -> Iterator[None]:
        yield None
        steps.append("closed")

    @app.get("/")
    def endpoint(db: DbSession, background: BackgroundTasks) -> None:
        background.add_task(steps.append, "background")

    app.dependency_overrides[get_db] = fake_db
    TestClient(app).get("/")

    assert steps == ["closed", "background"]
