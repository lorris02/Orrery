from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import worker
from app.body_limit import BodyLimit
from app.config import settings
from app.protection import protect
from app.routers import account, auth, charts, github, jobs, notifications, repos
from app.routers import settings as settings_router
from app.services.breaches import LeakedPasswordError
from app.services.errors import ServerBusyError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if settings.run_worker:
        worker.start()
    yield
    if settings.run_worker:
        await run_in_threadpool(worker.stop)


app = FastAPI(
    title="Orrery API",
    lifespan=lifespan,
    openapi_url="/openapi.json" if settings.api_docs else None,
)

app.add_middleware(BodyLimit)
# Added before CORS, so the site can also read an answer that refuses a request.
app.middleware("http")(protect)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(github.router)
app.include_router(repos.router)
app.include_router(notifications.router)
app.include_router(settings_router.router)
app.include_router(charts.router)
app.include_router(account.router)
app.include_router(jobs.router)


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default response repeats the submitted values, including passwords.
    detail = [{key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


@app.exception_handler(LeakedPasswordError)
def leaked_password(request: Request, exc: LeakedPasswordError) -> JSONResponse:
    problem = {
        "type": "leaked_password",
        "loc": ["body", "password"],
        "msg": "This password was found in a data breach",
    }
    return JSONResponse({"detail": [problem]}, status_code=422)


@app.exception_handler(ServerBusyError)
def server_busy(request: Request, exc: ServerBusyError) -> JSONResponse:
    return JSONResponse(
        {"detail": "The server is busy, try again in a moment"},
        status_code=503,
        headers={"Retry-After": "10"},
    )


@app.head("/health", include_in_schema=False)
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
