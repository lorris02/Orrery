# Build log

## Setup (before task 1)
- Plan reset to start fresh: all tasks To do, `09-current-code.md` replaced by `09-dev-setup.md` (setup notes, ports, `.env` keys).
- Repo root is `C:\Projects\Github Tracker App`; remote `origin` = https://github.com/lorris02/Github-Tracker-App.
- `.claude/settings.json` has PowerShell versions of the Bash rules; `.env` and `.env.local/.development/.production/.test` are blocked by exact name so `.env.example` stays readable and writable.
- First commit (plan, CLAUDE.md, settings, .gitignore) goes straight to `main` so task branches have a base.

## Task 1 — Project setup
**Plan:** FastAPI app with `GET /health`, React (Vite) hello page, `docker-compose.yml` with Postgres 17 and Redis 7, backend venv and dev tooling (pytest, ruff, mypy).
**Files:** `docker-compose.yml`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/pyproject.toml`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/tests/test_health.py`, `frontend/` (Vite React template, trimmed to a hello page).
