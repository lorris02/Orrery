# Build log

## Setup (before task 1)
- Plan reset to start fresh: all tasks To do, `09-current-code.md` replaced by `09-dev-setup.md` (setup notes, ports, `.env` keys).
- Repo root is `C:\Projects\Github Tracker App`; remote `origin` = https://github.com/lorris02/Github-Tracker-App.
- `.claude/settings.json` has PowerShell versions of the Bash rules; `.env` and `.env.local/.development/.production/.test` are blocked by exact name so `.env.example` stays readable and writable.
- First commit (plan, CLAUDE.md, settings, .gitignore) goes straight to `main` so task branches have a base.

## Task 1 — Project setup
**Plan:** FastAPI app with `GET /health`, React (Vite) hello page, `docker-compose.yml` with Postgres 17 and Redis 7, backend venv and dev tooling (pytest, ruff, mypy).
**Files:** `docker-compose.yml`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/pyproject.toml`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/tests/test_health.py`, `frontend/` (Vite React template, trimmed to a hello page).

**Done.** Checks: pytest 2 passed, ruff and mypy (strict) clean, `npm run lint` clean, `npm run build` ok. Ran the app: Postgres and Redis healthy, `/health` returns `{"status":"ok"}` on 8001, React page at 5173 shows "Backend: Online".

**Each file's job**
- `docker-compose.yml`: Postgres 17 (127.0.0.1:5434) and Redis 7 (127.0.0.1:6380) with health checks; Postgres data in the new `postgres_data` volume.
- `backend/app/main.py`: FastAPI app, CORS for http://localhost:5173 with credentials (needed later for the auth cookie), `GET /health`.
- `backend/tests/test_health.py`: `/health` returns 200 `{"status":"ok"}`, and the CORS headers allow the frontend origin.
- `backend/pyproject.toml`: pytest, ruff and mypy settings (mypy strict over `app` and `tests`).
- `backend/requirements.txt` / `requirements-dev.txt`: runtime deps / test and lint tools, pinned.
- `backend/.env.example`: `DATABASE_URL`, `REDIS_URL` placeholders (not read by the code yet; used from task 2).
- `frontend/src/App.jsx`: hello page that calls `/health` and shows the backend status in an `<output>`.
- `frontend/src/api.js`: `API_URL` from `VITE_API_URL`, default http://localhost:8001.
- `frontend/src/index.css`: base typography and box model, BEM block `hello`.
- `frontend/eslint.config.js`: ESLint flat config with recommended, react-hooks, react-refresh and jsx-a11y rules.
- `frontend/.env.example`: `VITE_API_URL` placeholder.

**Key decisions**
- Ports moved because of other things running on this machine: Postgres 5433 → **5434** (`jobagent-db-1` is on 5433), API 8000 → **8001** (`dguard-dguard-1` is on 8000), Redis 6379 → **6380** (a native Windows `redis-server` is on 6379). `09-dev-setup.md` and `CLAUDE.md` updated.
- New volume `postgres_data` (`githubtrackerapp_postgres_data`) for a fresh start; the old `githubtrackerapp_pgdata` volume is left alone.
- Ports are bound to 127.0.0.1 so the dev database and Redis aren't reachable from the network.
- Compose falls back to `tracker`/`tracker`/`github_tracker` when `POSTGRES_USER/PASSWORD/DB` aren't set. These are local-only dev defaults, not real secrets, and let the stack start without a root `.env`. Real values come from `.env` on the VPS (task 22).
- Create-vite now scaffolds with oxlint; I swapped it for ESLint to match the plan (`04-stack.md`). ESLint is pinned to 9 because `eslint-plugin-jsx-a11y` doesn't support ESLint 10 yet.
- `no-unused-vars` ignores names starting with a capital letter or `_`, which is the old Vite template's fix for JSX components that core ESLint doesn't count as used.
- `httpx2` instead of `httpx` for the FastAPI test client: Starlette now warns that `httpx` is deprecated there.
- The hello page calls `/health` so the CORS and `API_URL` setup is checked end to end from the start.

**Packages added**
- Backend: fastapi 0.168.3, uvicorn[standard] 0.58.0; dev: pytest 9.2.0, httpx2 2.18.1, ruff 0.17.8, mypy 2.5.0.
- Frontend: react 19, react-dom 19, vite 8, @vitejs/plugin-react; dev: eslint 9, @eslint/js 9, eslint-plugin-react-hooks, eslint-plugin-react-refresh, eslint-plugin-jsx-a11y, globals.

**Not sure about**
- `eslint-plugin-jsx-a11y` is my addition, from the CLAUDE.md accessibility rule rather than the plan.
- Mailpit isn't in compose yet; it comes in task 4 (email).
- `.env.example` uses the placeholder password `change-me`. If you leave the compose defaults, set `DATABASE_URL` to use `tracker` when you fill `.env`.

## Task 2 — SQLAlchemy models and Alembic
**Plan:** settings loaded from `backend/.env`, SQLAlchemy engine and session, `User` model from `06-database.md`, Alembic set up with a first migration that creates `users`. Only `users` for now; other tables come with the tasks that need them.
**Files:** `backend/app/config.py`, `backend/app/db.py`, `backend/app/models.py`, `backend/alembic.ini`, `backend/alembic/` (`env.py`, `script.py.mako`, first migration), `backend/tests/test_migrations.py`, `backend/requirements.txt`.

**Status: built, not merged.** Postgres rejects the password in `backend/.env`. pytest (6 passed), `alembic upgrade head` and `alembic check` were run with `DATABASE_URL` set in the shell to the documented local default instead. ruff, mypy and `npm run lint` are clean. Still to do: rerun with `.env` alone, then mark Done and merge.

**Each file's job**
- `backend/app/config.py`: reads settings from the environment or `.env`; the app won't start without `DATABASE_URL`.
- `backend/app/db.py`: engine, `SessionLocal`, `Base`, and `get_db` (one session per request).
- `backend/app/models.py`: `User`, matching `06-database.md`.
- `backend/alembic/env.py`: runs migrations with the app's own engine and models, so the database URL lives only in `.env`, not in `alembic.ini`.
- `backend/alembic/versions/3b2d0d5af60a_create_users_table.py`: creates `users`.
- `backend/tests/test_migrations.py`: runs the migration, then checks columns, defaults and unique rules.

**Key decisions**
- Migration tests use the dev Postgres but work in a temporary schema inside a transaction that is always rolled back, so they never touch dev data. They need Docker Postgres running.
- Settings errors hide their input, because Pydantic otherwise prints the values it read from `.env`.
- Constraints have fixed names so later migrations can change them.
- Timestamps are stored with a timezone.
- Only `DATABASE_URL` is a setting so far; `REDIS_URL` gets added by the task that first uses Redis.

**Packages added**
- sqlalchemy 2.0.59 (kept on 2.0 to match the plan; 2.1 is out), alembic 1.20.1, psycopg[binary] 3.3.10, pydantic-settings 2.16.4.

**Not sure about**
- The unique rule on `email` is case-sensitive, so task 3 needs to lowercase emails before saving.
