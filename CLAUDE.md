# CLAUDE.md — GitHub Tracker

You're building GitHub Tracker from the plan in `build-plan/`. Read `build-plan/README.md` first, then only the files the current task needs.

## Where things are
- `build-plan/02-requirements.md` — FR/NFR numbers the tasks point to
- `build-plan/06-database.md` — tables and columns
- `build-plan/07-api-endpoints.md` — every endpoint
- `build-plan/08-tasks.md` — task order, "done when" checks and status
- `build-plan/09-dev-setup.md` — Windows, Docker, ports, `.env` keys
- `BUILD_LOG.md` — your log of what you built and why

## How to work (solo)
- Work through the tasks in `08-tasks.md` in order without stopping for my ok. Nothing is built yet, so start at task 1.
- Before coding a task, write in `BUILD_LOG.md` in a few lines what it will add and which files it touches.
- Write the tests first, from the task's "done when" check, then the code. Never edit a test just to make it pass.
- After each task run the checks: `pytest`, `ruff check`, `mypy` in `backend/`; `npm run lint` in `frontend/`. Fix until they pass.
- Run the app and check the task works, not just the tests.
- Once it's verified, mark it Done in `08-tasks.md`, commit, push to the task branch, merge into main, then move on.
- Prefer small edits to existing files over rewriting whole files.
- Don't add anything the plan doesn't ask for. If the plan looks wrong or missing something, pick the sensible option, note it in `BUILD_LOG.md` and keep going.
- After each task, add to `BUILD_LOG.md`: each file's job, key decisions and why, packages added, anything you weren't sure about.
- Only stop if a task needs something from me (a key, an account) or the checks still fail after 3 tries.
- If a task turns out bigger than planned, split it into smaller steps in `08-tasks.md` (e.g. 6a, 6b), note why in `BUILD_LOG.md`, then build them one by one.
- When I ask, explain what you built and why so I understand the code.

## Code standards
- Backend: FastAPI routers → services → SQLAlchemy models; Pydantic schemas for all input and output; correct REST status codes; Alembic migration for every schema change.
- Security: never log or print secrets or tokens; secrets only in `.env`; hash passwords (Argon2), encrypt GitHub tokens.
- Frontend: semantic HTML (accessibility, SEO, readability), BEM class names, good typography and box model; use lint rules instead of comments.
- CSS: stylelint enforces BEM names and property order. Use the colour variables at the top of `index.css`; every colour must work in both themes. The accent (apricot by default) also means "saved only here", green means "still on GitHub", red only means errors and deleting.
- Check each page at 360, 768 and 1280 px, by keyboard only, and with an accessibility scan.
- Comments explain code only. Caveats and notes go in `BUILD_LOG.md`, not in code.

## Environment
- Windows + PowerShell. Use `New-Item`, not `touch`. Activate with `venv\Scripts\activate`.
- Run `alembic` and `uvicorn` from `backend/`. Docker Postgres is on port 5434, Redis on 6380, the API on 8001.

## Git and secrets
- One branch per task, e.g. `task-6-password-reset`.
- Short commit messages, e.g. `Add login and logout`.
- Never add Claude co-author or attribution lines.
- Make sure .env variables (including passwords, secrets and keys) are never pushed to GitHub. Keep `.env` in `.gitignore`.
- You must not read or write `.env`. Put placeholders for new keys and APIs in `.env.example` and list them in `BUILD_LOG.md`; I fill `.env` upon request.
- Never hardcode secrets in code or tests. Tests use fake values.
- Run `git status` before every commit. If a `.env` file or secret shows up, stop.
- Never force push or rewrite history.

## Safety
- Never run `docker compose down -v`, or anything that deletes data or drops the database.