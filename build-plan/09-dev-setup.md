# Dev setup

- Windows + PowerShell. Use `New-Item` (no `touch`), activate with `venv\Scripts\activate`.
- Docker Postgres is on port **5433** because a native Windows PostgreSQL 17 service uses 5432.
- Run `alembic` and `uvicorn` from `backend/` (that's where `.env` and `alembic.ini` are).
- Project lives outside OneDrive on purpose (OneDrive sync broke Alembic files and locked the venv).
- Mailpit inbox: http://localhost:8025. API docs: http://localhost:8000/docs. Frontend: http://localhost:5173.

## Ports

| Service | Port |
| --- | --- |
| Postgres (Docker) | 5433 |
| Redis | 6379 |
| Mailpit SMTP | 1025 |
| Mailpit web | 8025 |

## `.env` keys (`backend/.env`, placeholders in `backend/.env.example`)

- `DATABASE_URL`
- `REDIS_URL`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS`
- `JWT_SECRET`
- `COOKIE_SECURE`
