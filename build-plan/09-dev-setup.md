# Dev setup

- Windows + PowerShell. Use `New-Item` (no `touch`), activate with `venv\Scripts\activate`.
- Docker Postgres is on port **5434**: a native Windows PostgreSQL 17 service uses 5432 and another project's container uses 5433.
- Docker Redis is on port **6380** because a native Windows `redis-server` uses 6379.
- The API runs on port **8001** because another project uses 8000: `uvicorn app.main:app --reload --port 8001`.
- In `backend/.env`, use `127.0.0.1` instead of `localhost` for Postgres, Redis and Mailpit: Windows tries IPv6 first for `localhost`, which adds about 2 seconds to every new connection.
- Emails and scheduled jobs need two more programs, each in its own terminal from `backend/`:
  - worker: `celery -A app.celery_app worker --pool=solo --loglevel=info` (`--pool=solo` is only for Windows)
  - scheduler: `celery -A app.celery_app beat --loglevel=info`
  - Neither reloads code. After pulling or changing backend code, press `Ctrl+C` in both terminals and start them again. An old worker keeps running the old checks.
- Run `alembic` and `uvicorn` from `backend/` (that's where `.env` and `alembic.ini` are).
- Project lives outside OneDrive on purpose (OneDrive sync broke Alembic files and locked the venv).
- Mailpit inbox: http://localhost:8025. API docs: http://localhost:8001/docs. Frontend: http://localhost:5173.
- Docker Postgres defaults to user `tracker`, password `tracker`, database `github_tracker` (local only, bound to 127.0.0.1). To change them, set `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` in a root `.env` before the first `docker compose up`, and match `DATABASE_URL`.

## Ports

| Service | Port |
| --- | --- |
| API (uvicorn) | 8001 |
| Frontend (Vite) | 5173 |
| Postgres (Docker) | 5434 |
| Redis (Docker) | 6380 |
| Mailpit SMTP | 1025 |
| Mailpit web | 8025 |

## `.env` keys (`backend/.env`, placeholders in `backend/.env.example`)

- `DATABASE_URL`
- `REDIS_URL`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS`
- `JWT_SECRET`
- `COOKIE_SECURE`
- `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` (from the GitHub App)
- `ENCRYPTION_KEY` (Fernet key for stored GitHub tokens)
- `FRONTEND_URL` (optional, defaults to http://localhost:5173)
- `API_URL` (optional, defaults to http://localhost:8001; GitHub sends users back here)
- `CRON_SECRET`, `RUN_WORKER`, `CLIENT_IP_HEADER` (live site only; leave them out locally)

Frontend: `VITE_API_URL` in `frontend/.env` (defaults to http://localhost:8001).
