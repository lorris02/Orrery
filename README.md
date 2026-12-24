# Orrery

GitHub doesn't tell you when someone follows or unfollows you, or stars or unstars a repo, and it deletes repo traffic after 14 days. Orrery checks every hour, keeps that history, and sends you the changes by email or in the app.

Open source under the [MIT license](LICENSE). Live at https://orrery.jonathanilori.com. The design docs are in [docs/](docs/README.md).

![The overview: a chart of views per day, with the days GitHub has deleted in orange](docs/images/overview.png)

- **Traffic that stays:** views and clones of every repo, past GitHub's 14 days.
- **Who came and went:** new and lost followers and stars, plus fork counts, checked every hour.
- **Alerts your way:** in the app, by email, or as a weekly summary.
- **Read-only:** the GitHub App can't change anything in your account.

![The repo list in the dark theme, with a small views chart for each repo](docs/images/repos-dark.png)

Found a bug or want to help? See [CONTRIBUTING.md](CONTRIBUTING.md). For security problems, see [SECURITY.md](SECURITY.md).

Designed and directed by [Jonathan Ilori](https://github.com/lorris02), with Claude Code as the AI coding agent.

## Setup

You need Docker, Python 3.11, and Node 24. The commands below are for Windows PowerShell. On macOS or Linux, activate the venv with `source venv/bin/activate`.

1. Start Postgres, Redis, and Mailpit:

   ```powershell
   docker compose up -d
   ```

2. Set up the API, from `backend/`:

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements-dev.txt
   Copy-Item .env.example .env
   alembic upgrade head
   uvicorn app.main:app --reload --port 8001
   ```

   Fill in `.env` before the first run (see [Environment keys](#environment-keys)).

3. Start the job worker and the scheduler, each in its own terminal from `backend/` with the venv active. Emails and the hourly checks need both:

   ```powershell
   celery -A app.celery_app worker --pool=solo --loglevel=info
   celery -A app.celery_app beat --loglevel=info
   ```

   `--pool=solo` is only needed on Windows. Neither reloads code: after you change or pull backend code, stop both with `Ctrl+C` and start them again.

4. Start the website, from `frontend/`:

   ```powershell
   npm install
   npm run dev
   ```

Then open http://localhost:5173. Emails sent in development land in Mailpit at http://localhost:8025, and the API docs are at http://localhost:8001/docs.

### Ports

| Service | Port |
| --- | --- |
| API (uvicorn) | 8001 |
| Website (Vite) | 5173 |
| Postgres (Docker) | 5434 |
| Redis (Docker) | 6380 |
| Mailpit SMTP | 1025 |
| Mailpit web | 8025 |

The ports avoid the defaults, so they don't clash with a Postgres or Redis already on your computer.

### Environment keys

`backend/.env` (placeholders are in `backend/.env.example`):

- `DATABASE_URL`, `REDIS_URL`
- `MIGRATION_DATABASE_URL` (optional): the database owner's address, used only by `alembic`. Leave it out locally, where `DATABASE_URL` already has every right.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS`
- `JWT_SECRET`, `COOKIE_SECURE`
- `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, from your GitHub App
- `GITHUB_APP_SLUG` (optional), the name in your GitHub App's address, `github.com/apps/<name>`. The install button needs it.
- `ENCRYPTION_KEY`, a Fernet key for stored GitHub tokens
- `FRONTEND_URL`, `API_URL` (optional, default to the local addresses above)
- `CRON_SECRET`, `RUN_WORKER`, `CLIENT_IP_HEADER` (live site only, leave them out locally)

`frontend/.env`: `VITE_API_URL` (optional, defaults to http://localhost:8001).

On Windows, use `127.0.0.1` instead of `localhost` in `.env`. Windows tries IPv6 first for `localhost`, which adds about 2 seconds to every new connection.

Docker Postgres uses the user `tracker`, password `tracker`, and database `github_tracker` by default, reachable only from your computer. To change them, set `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` in a root `.env` before the first `docker compose up`, and match `DATABASE_URL`.

### Checks

From `backend/`: `pytest`, `ruff check`, `mypy`. From `frontend/`: `npm run lint`.
