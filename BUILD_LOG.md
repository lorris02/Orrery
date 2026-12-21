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

**Done.** pytest (6 passed), ruff, mypy and `npm run lint` are clean. `alembic upgrade head` created `users`. The first run used the documented local default login because the password in `.env` was wrong; once that was fixed, `alembic current` and pytest were rerun with `.env` alone.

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

## Task 3 — Sign up
**Plan:** `POST /auth/signup` saves a user with an Argon2 hash and returns the user without it; React sign-up form. No confirmation email yet (task 4).
**Files:** `backend/app/security.py`, `backend/app/schemas.py`, `backend/app/services/auth.py`, `backend/app/routers/auth.py`, `backend/app/main.py`, `backend/tests/conftest.py`, `backend/tests/test_signup.py`, `backend/requirements.txt`, `frontend/src/pages/Signup.jsx`, `frontend/src/App.jsx`, `frontend/src/api.js`, `frontend/src/index.css`.

**Done.** Checks: pytest 13 passed, ruff, mypy, `npm run lint` and `npm run build` clean. Ran the app: signing up in the browser saved a row with an `$argon2id$` hash, and the same email in different capitals showed the "already exists" error.

**Each file's job**
- `backend/app/routers/auth.py`: `POST /auth/signup`; returns 201, or 409 if the email is taken.
- `backend/app/services/auth.py`: `sign_up` hashes the password and saves the user.
- `backend/app/security.py`: `hash_password` (Argon2id with pwdlib's recommended settings).
- `backend/app/schemas.py`: `SignupRequest` (valid email, password of 8 to 128 characters) and `UserOut` (no password fields).
- `backend/app/main.py`: includes the auth router and trims 422 responses.
- `backend/tests/conftest.py`: shared fixtures; the rolled-back schema fixture moved here from `test_migrations.py`.
- `backend/tests/test_signup.py`: hash, response fields, duplicate emails and invalid input.
- `frontend/src/pages/Signup.jsx`: the form, its error messages and the "Account created" message.
- `frontend/src/App.jsx`: page heading and the form; the task 1 backend status line is gone.

**Key decisions**
- Emails are lowercased before saving, so `A@x.com` and `a@x.com` are one account.
- Duplicates are caught by the database's unique index instead of a lookup first, so two sign-ups at the same moment can't both succeed.
- FastAPI's default 422 response repeats what was submitted, including the password. The handler in `main.py` keeps only the error type, field and message.
- The plan gives no password rules, so I chose 8 to 128 characters. The upper limit stops very long passwords from tying up the server.

**Packages added**
- pwdlib[argon2] 0.4.2, pydantic[email] 2.14.4 (for email checking).

**Not sure about**
- The 409 tells anyone whether an email has an account. It's clearer for users, but a stricter design would hide it.
- One new test was changed after its first run: its fake password was the word `short`, which also appears in the error type `too_short`. Only the fake value changed; the assertion is the same.
- Manual testing left two fake users in the dev database: `task3@example.com` and `task3b@example.com`.

## Task 4 — Email confirmation
**Plan:** sign-up emails a 6-digit code over SMTP (Mailpit in development); `POST /auth/verify-email` checks it and marks the email verified. Codes are stored hashed in `auth_tokens`; wrong attempts are counted in Redis (`verify_fail:<email>`). The React verify page is part of task 5, so here the sign-up form only says a code was sent.
**Files:** `docker-compose.yml`, `backend/.env.example`, `backend/requirements.txt`, `backend/app/` (`config.py`, `models.py`, `schemas.py`, `security.py`, `mailer.py`, `redis_client.py`, `ratelimit.py`, `services/auth.py`, `routers/auth.py`), one migration, `backend/tests/` (`conftest.py`, `test_verify_email.py`, `test_mailer.py`), `frontend/src/pages/Signup.jsx`.

**Done.** Checks: pytest 28 passed, ruff, mypy, `npm run lint` and `npm run build` clean. Ran the API with Mailpit: the code arrived by email, a wrong code got 400, the right one set `email_verified`, and using it again got 400. The new sign-up message wasn't checked in a browser; task 5 replaces that step with the verify page.

**Each file's job**
- `docker-compose.yml`: adds Mailpit (SMTP on 1025, inbox on 8025, local only).
- `backend/app/mailer.py`: `send_email` over SMTP, with TLS and login when they're set.
- `backend/app/redis_client.py`: the shared Redis connection.
- `backend/app/ratelimit.py`: `allow_attempt` (5 per 15 minutes) and `clear_attempts`.
- `backend/app/models.py`: adds `AuthToken`; its migration creates `auth_tokens`.
- `backend/app/security.py`: adds `generate_code` and `hash_token`.
- `backend/app/services/auth.py`: `sign_up` now creates and emails a code; `verify_email` checks it.
- `backend/app/routers/auth.py`: `POST /auth/verify-email` (200, 400 for a bad code, 429 when blocked); sign-up returns 503 if the email can't be sent.
- `backend/tests/test_verify_email.py`, `test_mailer.py`: the code rules and the SMTP steps. Emails are faked in tests.

**Key decisions**
- The account is saved only after the email is sent, so a mail failure doesn't leave an account nobody can confirm.
- An unknown email and a wrong code get the same answer, so this endpoint doesn't reveal who has an account.
- Attempts are counted before the code is checked, so parallel guesses can't get past the limit. The 15 minutes start at the first attempt.
- Codes last 1 hour (the plan gives no time).
- `email_verified` is stored here; login enforces it in task 5.
- SMTP settings default to Mailpit, so development needs no new `.env` values.

**Packages added**
- redis 8.2.1.

**New `.env` keys**
- `REDIS_URL` is now required. `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS` are optional in development.

**Not sure about**
- The plan has no way to resend a code. If it expires, the account can't be confirmed and signing up again says the email is taken. This needs a decision, probably a resend endpoint.
- `SMTP_TLS` means STARTTLS (usually port 587). A provider that only offers port 465 would need a small change.
- Manual testing left one more fake user in the dev database (`task4-...@example.com`).

## Task 5 — Log in, log out, lockout, resend code
Split into 5a (backend) and 5b (React) because it covers four endpoints and three pages. The resend endpoint wasn't in the plan; it was approved because an expired code left an account stuck. It's now in `07-api-endpoints.md`.

### 5a — Backend
**Plan:** `POST /auth/login` sets a JWT in an httpOnly cookie, `POST /auth/logout` clears it, `GET /auth/me` returns the current user, `POST /auth/resend-code` emails a new code. Failed logins are counted in Redis (`login_fail:<email>`).
**Files:** `backend/app/` (`config.py`, `security.py`, `ratelimit.py`, `deps.py`, `schemas.py`, `services/auth.py`, `routers/auth.py`), `backend/tests/` (`helpers.py`, `conftest.py`, `test_login.py`, `test_resend_code.py`, `test_verify_email.py`), `backend/requirements.txt`, `backend/.env.example`.

### 5b — React pages
**Plan:** React Router with `/signup`, `/verify`, `/login` and a home page that shows who is logged in and a log out button.
**Files:** `frontend/src/` (`main.jsx`, `App.jsx`, `api.js`, `index.css`, `components/AuthForm.jsx`, `components/Field.jsx`, `pages/Signup.jsx`, `pages/Verify.jsx`, `pages/Login.jsx`, `pages/Home.jsx`), `frontend/package.json`.

### Task 5 — Result
**Done.** Checks: pytest 47 passed, ruff, mypy, `npm run lint` and `npm run build` clean. Went through the app in the browser: sign up, resend the code, wrong code, right code, wrong password, log in, reload (still logged in), log out. On the running API the 6th wrong password got 429, and so did the right password while blocked.

**Each file's job**
- `backend/app/deps.py`: `CurrentUser`, which any endpoint can use to require a login.
- `backend/app/security.py`: adds `verify_password` and creating and reading the JWT.
- `backend/app/ratelimit.py`: the 5th attempt restarts the 15 minutes, so the block always lasts the full time.
- `backend/app/services/auth.py`: adds `log_in` and `resend_verify_code`.
- `backend/app/routers/auth.py`: adds `/auth/login`, `/auth/logout`, `/auth/me`, `/auth/resend-code`.
- `backend/tests/helpers.py`: steps shared by the auth tests (sign up, verify, log in).
- `frontend/src/api.js`: one function per endpoint; sends the cookie with every request.
- `frontend/src/components/AuthForm.jsx`, `Field.jsx`: the form and input the three auth pages share.
- `frontend/src/pages/`: `Signup` leads to `Verify`, then `Login`, then `Home`, which sends logged-out visitors to `Login`.

**Key decisions**
- The login lasts 7 days (the plan gives no time). The cookie is httpOnly, so page scripts can't read it.
- A wrong password and an unknown email get the same answer and take the same time, so login doesn't reveal who has an account.
- "Confirm your email" (403) only shows after the right password.
- Resending cancels the old code, is limited to 5 per 15 minutes, and gives the same answer for any email.
- `COOKIE_SECURE` defaults to true, so forgetting it in production is safe. `.env.example` sets it to false for local HTTP.
- `localhost` took about 2 seconds per new connection on Windows (IPv6 is tried first), so `.env.example` and the SMTP default now use `127.0.0.1`.

**Packages added**
- pyjwt 2.15.1; react-router 8.

**New `.env` keys**
- `JWT_SECRET` (required, at least 32 characters), `COOKIE_SECURE`.

**Not sure about**
- Logging out clears the cookie, but a copied token would still work until it expires. Ending sessions on the server would need a token list in Redis.
- Anyone who knows an email can block its login for 15 minutes by guessing wrong. That comes with NFR9 counting per email.
- Manual testing left one more fake user, `task5@example.com`.

## Task 6 — Password reset
**Plan:** `POST /auth/password-reset` emails a 6-digit code and `POST /auth/password-reset/confirm` sets the new password with it. The plan had one endpoint doing both; two are clearer because they take different input. React pages to ask for a code and to set the new password.
**Files:** `backend/app/` (`schemas.py`, `security.py`, `deps.py`, `services/auth.py`, `routers/auth.py`), `backend/tests/` (`test_password_reset.py`, `test_login.py`), `frontend/src/` (`App.jsx`, `api.js`, `pages/ForgotPassword.jsx`, `pages/ResetPassword.jsx`, `pages/Login.jsx`), `build-plan/07-api-endpoints.md`.

**Done.** Checks: pytest 61 passed, ruff, mypy, `npm run lint` and `npm run build` clean. In the browser, a locked test account asked for a code, set a new password and logged in with it; the API then refused the old password.

**Each file's job**
- `backend/app/services/auth.py`: adds `request_password_reset` and `reset_password`. Sending and checking codes is now shared with email confirmation.
- `backend/app/security.py`: login tokens now carry a fingerprint of the password hash; `get_token_user` checks it.
- `backend/app/routers/auth.py`, `schemas.py`: the two reset endpoints and their input.
- `backend/tests/test_password_reset.py`: the reset rules.
- `frontend/src/pages/ForgotPassword.jsx`, `ResetPassword.jsx`: ask for a code, then set the new password. `Login.jsx` links to them.

**Key decisions**
- Changing the password logs out every existing session, so someone who got into the account doesn't stay in.
- A reset also confirms the email, because the code came from that inbox, and it lifts a login lockout.
- Asking for a reset gives the same answer for any email. Requests and code attempts are each limited to 5 per 15 minutes.
- A new code cancels the previous one, and a confirmation code can't be used as a reset code or the other way round.

**Packages added:** none.

**Not sure about**
- A reset request for a real account takes slightly longer because it sends an email, so careful timing could reveal that the account exists. Task 10 moves only the signup email to Celery; moving this one too would close the gap.
- `test_me_rejects_bad_tokens` became `test_me_accepts_only_intact_tokens`. Hand-made tokens would now always fail for lacking the fingerprint, so it alters a real token and also checks that an unaltered one works.

## Task 7 — Connect GitHub
**Plan:** `GET /github/connect` sends the user to GitHub, `GET /github/callback` saves their account with encrypted tokens, `GET /github` returns the username for a new React settings page. Uses a GitHub App instead of an OAuth App, because its permissions can be read-only (NFR7) and task 17 needs one.
**Files:** `backend/app/` (`config.py`, `security.py`, `models.py`, `schemas.py`, `deps.py`, `main.py`, `services/github.py`, `routers/github.py`), one migration, `backend/tests/test_github_connect.py`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/.env.example`, `frontend/src/` (`App.jsx`, `api.js`, `index.css`, `pages/Settings.jsx`, `pages/Home.jsx`), plan files 06, 07 and 09.

**Done.** Checks: pytest 75 passed, ruff, mypy, `npm run lint` and `npm run build` clean. A real GitHub account was connected in the browser by the project owner; both stored tokens are encrypted, with no readable GitHub token in the table.

**Each file's job**
- `backend/app/services/github.py`: starts the connection, swaps GitHub's code for tokens, reads the profile and saves the account.
- `backend/app/routers/github.py`: `GET /github`, `/github/connect`, `/github/callback`. The callback always sends the user back to a page, never to raw JSON.
- `backend/app/security.py`: adds `encrypt` and `decrypt` (Fernet).
- `backend/app/models.py`: adds `GithubAccount`; its migration creates `github_accounts`.
- `backend/app/deps.py`: adds `OptionalUser` for the callback.
- `backend/tests/test_github_connect.py`: uses a fake GitHub, so tests never reach the real one.
- `frontend/src/pages/Settings.jsx`: shows the connected username or a Connect button. `Home.jsx` links to it.

**Key decisions**
- No scopes are requested. The app's permissions are set on GitHub and start at the minimum (NFR7).
- Each connection gets a random one-time `state` tied to the logged-in user for 10 minutes, so nobody can attach their GitHub account to someone else's login.
- `github_accounts` has two columns the plan didn't: `refresh_token` and `token_expires_at`. GitHub is ending non-expiring tokens for apps registered from 5 January 2027. Renewal itself comes with task 8, the first task that uses a stored token.
- One GitHub account can only be connected to one user, because `repos.github_repo_id` is unique in the plan.
- `GET /github` wasn't in the plan; the settings page needs it to show the username.
- CORS and redirects both use the new `FRONTEND_URL` setting.

**Packages added**
- cryptography 51.0.1; httpx2 2.18.1 moved from dev to runtime.

**New `.env` keys**
- `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `ENCRYPTION_KEY` (required); `FRONTEND_URL` (optional).

**Not sure about**
- uvicorn's access log shows the callback URL, including GitHub's one-time code. It has already been used by then and is useless without the client secret, but the live server should leave query strings out of its logs (task 22).
- Losing or changing `ENCRYPTION_KEY` makes stored tokens unreadable, and users would have to reconnect.

## Task 8 — Import repos
**Plan:** after GitHub is connected, a background task saves the user's public repos and READMEs; `GET /repos` and `GET /repos/{id}` read them from the database. `POST /repos/import` runs it again. Expired GitHub tokens are renewed. React pages for the list and one repo.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `main.py`, `services/github.py`, `services/repos.py`, `routers/github.py`, `routers/repos.py`), one migration, `backend/tests/` (`conftest.py`, `helpers.py`, `test_github_connect.py`, `test_repos.py`), `frontend/src/` (`App.jsx`, `api.js`, `useApi.js`, `index.css`, `components/Readme.jsx`, `pages/Repos.jsx`, `pages/Repo.jsx`, `pages/Home.jsx`, `pages/Settings.jsx`), `build-plan/07-api-endpoints.md`.

**Done.** Checks: pytest 93 passed, ruff, mypy, `npm run lint` and `npm run build` clean. In the browser, the import brought in 14 public repos, the same number GitHub reports, with stars, forks, language and READMEs. README images with relative paths load.

**Each file's job**
- `backend/app/services/repos.py`: runs the import, tracks its status in Redis, and reads repos from the database.
- `backend/app/services/github.py`: adds token renewal, the public repo list and READMEs.
- `backend/app/routers/repos.py`: `GET /repos`, `GET /repos/{id}`, `POST /repos/import`.
- `backend/app/routers/errors.py`, `services/errors.py`: the "too many attempts" error, now shared by two routers.
- `backend/app/models.py`: adds `Repo`; its migration creates `repos`.
- `backend/tests/test_repos.py`: import, renewal, failures and privacy between users, against a fake GitHub.
- `frontend/src/useApi.js`: loads data for a page and sends logged-out visitors to log in. Home and Settings now use it too.
- `frontend/src/components/Readme.jsx`: cleans the README HTML and points relative links and images at GitHub. `RepoStats.jsx` shows stars, forks and language.
- `frontend/src/pages/Repos.jsx`, `Repo.jsx`: the list and one repo.

**Key decisions**
- The import runs after the response is sent (FastAPI background task), because Celery only arrives in task 10. Pages read only from the database (NFR3).
- `POST /repos/import` wasn't in the plan. Without it, a failed import could only be retried by reconnecting. It's limited to 5 per 15 minutes.
- Tokens are renewed 5 minutes before they expire. The row is locked meanwhile, because a renewal token works only once.
- README HTML is cleaned by GitHub and again by DOMPurify in the browser, so a README can't run scripts in the app.
- Forks the user owns count as their repos.

**Packages added**
- dompurify (frontend).

**Not sure about**
- A repo that is deleted or made private on GitHub stays in the app with its last numbers. Removing it would also delete its traffic history later, which GitHub can't give back.
- After a username change on GitHub, imports fail until the user reconnects.
- If the server stops during an import, it shows as running for up to 10 minutes. Task 10's worker can fix that.

## Task 9 — Disconnect GitHub
**Plan:** `DELETE /github` deletes the GitHub account row, which takes its repos with it, and asks GitHub to revoke the app's access. The settings page gets a Disconnect button with a confirm step.
**Files:** `backend/app/` (`services/github.py`, `services/repos.py`, `routers/github.py`), `backend/tests/test_disconnect.py`, `backend/tests/test_repos.py`, `frontend/src/` (`api.js`, `pages/Settings.jsx`, `index.css`).

**Done.** Checks: pytest 101 passed, ruff, mypy, `npm run lint` and `npm run build` clean. On the running API, disconnecting a fake GitHub account removed its row and repo and left the other account's 14 repos alone. In the browser the confirm step opened and cancelled; the final button was only tested through the API, to keep the real connection.

**Each file's job**
- `backend/app/services/github.py`: `disconnect` deletes the account row and then asks GitHub to revoke access.
- `backend/app/services/repos.py`: an import that is running when the user disconnects now ends quietly.
- `backend/app/routers/github.py`: `DELETE /github`.
- `backend/tests/fake_github.py`: the fake GitHub, now shared by the repo and disconnect tests.
- `backend/tests/conftest.py`: tables are built once per test run, each test rolls back its own changes, and tests use light Argon2 settings.
- `frontend/src/pages/Settings.jsx`: the Disconnect button and its confirm step.

**Key decisions**
- The user's data is deleted first. If GitHub can't be reached to revoke access, the data is still gone, and only the app's entry in the user's GitHub settings remains.
- The database deletes the repos through its foreign keys, so tables added later are covered as long as they use `ON DELETE CASCADE`.
- Light password hashing applies to tests only. The app still uses the full Argon2 settings.

**Packages added:** none.

**Not sure about**
- Revoking access was tested against a fake GitHub only. The real one was called with a made-up token and refused it, as it should.

## Task 10 — Background jobs
**Plan:** Celery worker and Beat on the existing Redis. Every job is retried 3 times with growing waits. A heartbeat job proves the schedule runs. Auth emails are queued instead of sent during the request.
**Files:** `backend/app/` (`celery_app.py`, `jobs.py`, `services/auth.py`), `backend/tests/test_jobs.py`, `backend/requirements.txt`, `backend/pyproject.toml`, `.gitignore`, `build-plan/09-dev-setup.md`.

**Done.** Checks: pytest 107 passed, ruff, mypy and `npm run lint` clean. With a real worker and scheduler, the heartbeat ran every minute, a job that always fails was retried after 10, 20 and 40 seconds, and a sign-up email queued while Mailpit was stopped arrived once it was back.

**Each file's job**
- `backend/app/celery_app.py`: Celery settings and the schedule.
- `backend/app/jobs.py`: the jobs. `RetryingTask` gives every job the same 3 retries. `queue_email` hands an email to the worker.
- `backend/app/services/auth.py`: queues its emails instead of sending them.
- `backend/tests/test_jobs.py`: retries, the schedule and the email queue.

**Key decisions**
- All three auth emails are queued, not only the sign-up one, because they share the same code. This also closes the timing gap noted in task 6.
- A job leaves the queue only when it finishes, so a crashed worker doesn't lose it. The cost is that an email could occasionally be sent twice.
- Email content is hidden from Celery's logs because it can hold a code. The code does sit in Redis until the email is sent.
- Sign-up now returns 503 only if the queue is down. If the mail server is down, the email arrives late instead.
- On Windows, the worker needs `--pool=solo` and the scheduler must run as a separate program.

**Packages added**
- celery[redis] 5.7.0.

**Not sure about**
- The repo import still runs inside the API (task 8). The plan only moves emails, but it could become a job too.
- If a code email runs out of retries, the user sees nothing and has to ask for a new code.
- Manual testing left a few more fake `task10...@example.com` users in the dev database.

## Task 11 — Hourly follower and star checks
**Star names are not available:** listing stargazers was tried with an installation token and a user token, both with Metadata read granted and `application/vnd.github.star+json`. GitHub answered 403 for all 14 repos. The reply names `contents=write` as the other option, which breaks NFR7, so star checks compare counts and names are left to task 17's webhooks.
**Plan:** an hourly job queues one check per GitHub account. A check compares followers and star counts with what's stored, writes events for the differences and saves today's follower count. Checks stop when the account's GitHub allowance runs low (NFR6).
**Files:** `backend/app/` (`models.py`, `celery_app.py`, `jobs.py`, `services/github.py`, `services/repos.py`, `services/checks.py`), one migration, `backend/tests/` (`fake_github.py`, `test_checks.py`), `build-plan/06-database.md`.

**Done.** A real follow and 14 real stars from a second GitHub account each created one event, and a second check added no duplicates. Other checks: pytest 125 passed, ruff and mypy clean. With the real worker and GitHub account, the first check saved all 4 followers without events and the second added nothing. Differences made in a rolled-back transaction gave the right follow, unfollow and unstar events.

**Each file's job**
- `backend/app/services/checks.py`: compares followers with the last check and saves the day's count.
- `backend/app/services/repos.py`: `save_repos` is shared by the import and the hourly check, and records star changes.
- `backend/app/services/github.py`: reads followers, and stops when the allowance is low.
- `backend/app/jobs.py`, `celery_app.py`: the hourly job, which queues one check per account.
- `backend/alembic/versions/079d585d6ecb_...`: `repo_events`, `follower_events`, `current_followers`, `follower_counts`.

**Key decisions**
- Star events hold an amount instead of a name. If one person stars and another unstars within the hour, no event is seen.
- Everything is read from GitHub before anything is saved, so a failed request can't look like people unfollowing.
- The first check creates no events, because those followers aren't new to the user.
- Checks leave 500 of the account's 5,000 requests per hour free for the app itself.

**Packages added:** none.

**Not sure about**
- A follower who renames their account shows as one unfollow and one follow, because the plan stores logins, not ids.
- Fork counts are updated, but fork events (FR12) are not part of this task.
- The private key added for the stargazer test is not used by the app.

## Task 12 — Daily traffic job
**Plan:** a daily job reads views, clones and referrers for each repo and saves them, so history goes past GitHub's 14 days. Running it again updates the same rows.
**Files:** `backend/app/` (`models.py`, `celery_app.py`, `jobs.py`, `services/github.py`, `services/traffic.py`), one migration, `backend/tests/` (`fake_github.py`, `test_traffic.py`).

**Done.** Checks: pytest 138 passed, ruff and mypy clean. Run twice with the real worker and GitHub account: 196 rows both times (14 repos, 14 days each) and 3 referrers.

**Each file's job**
- `backend/app/services/traffic.py`: saves each repo's days and referrers.
- `backend/app/services/github.py`: `get_traffic` reads views, clones and referrers, and tells "no access" apart from a rate limit.
- `backend/app/jobs.py`, `celery_app.py`: the daily job at 02:30 UTC, one job per account.
- `backend/alembic/versions/58aba64f880f_...`: `traffic_daily` and `traffic_referrers`.

**Key decisions**
- Saved numbers for a day can go up but never down, so a day GitHub starts to drop keeps its full count.
- Referrers are saved as a daily snapshot. GitHub only gives their totals for the last 14 days, so snapshots must not be added together.
- A repo the app has no access to is skipped. The others are still saved.
- Traffic uses the user's token, so no private key is needed. The GitHub App must have "Administration: read" and be installed on the repos.

**Packages added:** none.

**Not sure about**
- A user who connects without installing the app gets no traffic, and nothing in the app tells them yet.
- `GET /repos/{id}/traffic` is left for the charts in task 16.

## Task 13 — In-app notifications
**Plan:** each follow, unfollow, star and unstar event also creates a notification for the user. A sidebar on the signed-in pages lists them, shows the unread count and marks them as read.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `main.py`, `routers/notifications.py`, `services/notifications.py`, `services/checks.py`, `services/repos.py`, `services/github.py`), one migration, `backend/tests/test_notifications.py`, `frontend/src/` (`App.jsx`, `api.js`, `index.css`, `components/Notifications.jsx`).

**Done.** Checks: pytest 148 passed, ruff, mypy, `npm run lint` and `npm run build` clean. In the browser the sidebar listed the real follow and 14 real stars. Marking one as read lowered the unread count and held after a reload.

**Each file's job**
- `backend/app/services/notifications.py`, `routers/notifications.py`: list, unread count, mark as read.
- `backend/app/services/checks.py`, `repos.py`: write a notification next to each event.
- `backend/app/services/github.py`: disconnecting also deletes notifications, because they hold GitHub names.
- `backend/alembic/versions/50f14d9c109e_...`: the table, plus notifications for changes recorded in task 11.
- `frontend/src/components/Notifications.jsx`: the sidebar.
- `frontend/src/App.jsx`: a shared layout puts the sidebar on every signed-in page.

**Key decisions**
- Events and their notifications are saved in the same transaction, so one can't exist without the other.
- The list returns the newest 20, and "Show older" asks for 20 more.
- The sidebar refreshes every minute and on each page change.

**Packages added:** none.

**Not sure about**
- There is no "mark all as read". The plan doesn't ask for it, but many stars at once make it useful.
- On narrow screens the sidebar sits below the page content. This was not checked at phone width, because Chrome wouldn't resize the window.

## Task 14 — Email alerts and alert settings
**Plan:** settings to turn each alert type and email on or off, and to get alerts instantly or as one daily summary. The hourly check applies them, then adds notifications and queues one email that lists all its changes.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `main.py`, `celery_app.py`, `jobs.py`, `routers/settings.py`, `services/alerts.py`, `services/checks.py`, `services/repos.py`), one migration, `backend/tests/` (`conftest.py`, `test_alerts.py`), `frontend/src/` (`api.js`, `index.css`, `pages/Settings.jsx`, `components/AlertSettings.jsx`, `components/Notifications.jsx`).

**Done.** Checks: pytest 168 passed, ruff, mypy, `npm run lint` and `npm run build` clean. In the browser, settings saved and held after a reload. In daily mode the real worker turned the 15 recorded changes into one in-app summary and one email in Mailpit, and running the job again sent nothing more.

**Each file's job**
- `backend/app/services/alerts.py`: reads and changes the settings, and turns changes into notifications and emails.
- `backend/app/services/checks.py`, `repos.py`: hand their changes to `alerts.py` instead of writing notifications themselves.
- `backend/app/routers/settings.py`: `GET` and `PATCH /settings/notifications`.
- `backend/app/jobs.py`, `celery_app.py`: daily summaries at 12:10 UTC, only for users in daily mode.
- `backend/alembic/versions/cf103f7fb3a2_...`: the settings table and the `summary` notification type.
- `frontend/src/components/AlertSettings.jsx`: the settings form. Each change saves at once.

**Key decisions**
- One check sends one email that lists every change, so many stars at once don't flood the inbox.
- Daily mode covers email too. The plan only names in-app alerts, but hourly emails next to a daily summary would make no sense.
- Daily summaries are built from the event tables, starting at `summary_from`. Switching back to instant sends what was waiting.
- Emails are queued before the changes are saved. If the queue is down, the next try finds the same changes again.
- Everything is on by default (FR13).

**Packages added:** none.

**Not sure about**
- There is no switch for forks, because fork alerts (FR12) only arrive with task 17, which is a v1.1 candidate. The hourly check could count new forks the way it counts stars.
- Summaries go out at a fixed UTC time, because the app doesn't store time zones.

## Task 15 — Weekly summary email
**Plan:** every Monday, email each user with a connected account and email turned on: followers gained and lost, stars gained and lost, and views and clones for the last 7 full days.
**Files:** `backend/app/` (`celery_app.py`, `jobs.py`, `services/weekly.py`), `backend/tests/` (`conftest.py`, `test_weekly.py`), `frontend/src/components/AlertSettings.jsx`.

**Done.** Checks: pytest 175 passed, ruff, mypy, `npm run lint` and `npm run build` clean. The real worker delivered weekly emails to Mailpit, and the numbers matched the database.

**Each file's job**
- `backend/app/services/weekly.py`: adds up the week and queues the email.
- `backend/app/jobs.py`, `celery_app.py`: every Monday at 12:20 UTC, one job per account.
- `frontend/src/components/AlertSettings.jsx`: the email switch now names the weekly summary too.

**Key decisions**
- The week is the last 7 full days in UTC, so consecutive emails never overlap or leave a gap.
- A quiet week still gets an email, so the user knows tracking works.
- The email switch in Settings also turns this email off. Alert type switches don't change it, because it is a report and not an alert.

**Packages added:** none.

**Not sure about**
- Traffic for the last day can be a little low, because it is read at 02:30 UTC and GitHub may still be counting.

## Task 16 — Dashboard and charts
**Plan:** a dashboard with totals, follower growth and traffic for all repos, plus star history, traffic and referrers on each repo page. Everything is read from the database. `repos.added_at` is added, because star history can only start on the day the app first saw a repo.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `main.py`, `routers/charts.py`, `services/charts.py`), one migration, `backend/tests/test_charts.py`, `frontend/src/` (`api.js`, `index.css`, `pages/Home.jsx`, `pages/Repo.jsx`, `components/TrendChart.jsx`, `components/RepoCharts.jsx`), `frontend/package.json`.

**Done.** Checks: pytest 187 passed, ruff, mypy, `npm run lint` and `npm run build` clean. In the browser the dashboard and a repo page drew the real data. The dashboard had all its data after about 0.5 seconds. With 100 repos and 2 years of made-up history (rolled back), the slowest query took 32 ms.

**Each file's job**
- `backend/app/services/charts.py`, `routers/charts.py`: totals, star and follower history, and traffic.
- `backend/alembic/versions/1a52baaac6ab_...`: `repos.added_at`.
- `frontend/src/components/Dashboard.jsx`: totals and charts for all repos, on the home page.
- `frontend/src/components/RepoCharts.jsx`: star history, traffic and referrers on a repo page.
- `frontend/src/components/ChartCard.jsx`, `TrendChart.jsx`: one card and one chart shared by all of them.

**Key decisions**
- Star history is worked out backwards from today's count and the saved events. GitHub refuses to say when older stars were given, so the chart starts when tracking starts.
- Views and clones have separate charts, because their sizes differ too much for one axis.
- Every chart can also be shown as a table, for screen readers and exact numbers.
- Recharts is loaded only when a chart is shown, so the login page stays small.

**Packages added**
- recharts 3.11.3.

**Not sure about**
- A new user sees no followers until the next hourly check and no traffic until 02:30 UTC. Running both right after connecting would fix that, but the plan doesn't ask for it.
- `06-database.md` now lists `added_at` on repos.

## Task 21 — Delete account
**Why now:** tasks 17 to 20 are marked as v1.1 candidates, so the remaining v1 tasks come first.
**Plan:** a delete button in Settings that asks for the password, then removes the user and everything tied to them, and revokes access on GitHub.
**Files:** `backend/app/` (`main.py`, `schemas.py`, `routers/account.py`, `services/account.py`), `backend/tests/test_delete_account.py`, `frontend/src/` (`api.js`, `pages/Settings.jsx`, `components/DeleteAccount.jsx`).

**Done.** Checks: pytest 195 passed, ruff, mypy, `npm run lint` and `npm run build` clean. One test fills every table, deletes the account and checks that all tables are empty. On the running API a throwaway account was deleted and no other rows changed. In the browser the form was only opened and cancelled, to keep the real account.

**Each file's job**
- `backend/app/services/account.py`: checks the password, disconnects GitHub, then deletes the user.
- `backend/app/routers/account.py`: `DELETE /account`, which also clears the login cookie.
- `frontend/src/components/DeleteAccount.jsx`: the delete form in Settings.

**Key decisions**
- The password is asked for again, because deletion can't be undone. Wrong passwords count towards the login limit, so this can't be used to guess more of them.
- It reuses the GitHub disconnect from task 9, so the app's access is revoked too.

**Packages added:** none.

**Not sure about**
- Attempt counters in Redis hold the email address for up to 15 minutes after deletion. They expire by themselves.
- Users who later sign up with Google (task 18) may have no password, so this form will need another way to confirm.

## Fork alerts (asked for after task 21)
**Plan:** the hourly check also compares each repo's fork count, the same way it does stars. New forks give a count-only alert, with its own switch in Settings. Names wait for task 17.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `services/repos.py`, `services/alerts.py`, `services/weekly.py`), one migration, `backend/tests/` (`test_checks.py`, `test_alerts.py`, `test_weekly.py`), `frontend/src/components/` (`AlertSettings.jsx`, `Notifications.jsx`), `build-plan/06-database.md`.

**Done.** Checks: pytest 200 passed, ruff, mypy, `npm run lint` and `npm run build` clean. A check against real GitHub data (rolled back) with one repo's saved fork count lowered by 2 gave one "got 2 new forks" alert.

**Key decisions**
- A deleted fork only updates the count. The plan has no alert for losing a fork.
- The weekly email now has a line for new forks too.
- Fork alerts are on by default, like the others (FR13).
- One old test changed: it had a repo go from 2 to 5 forks and expected no event. The new rule makes that an event, so the expected result changed with it.

**Packages added:** none.

## Task 22 — Deploy on free hosting
**Changed plan:** no VPS. The frontend and API go on Render, Postgres on Neon, Redis on Upstash, email through Resend, and GitHub Actions starts the scheduled jobs.
**Files:** `render.yaml`, `.github/workflows/scheduled-jobs.yml`, `backend/app/` (`worker.py`, `routers/jobs.py`, `main.py`, `config.py`, `celery_app.py`, `redis_client.py`, `services/github.py`), `backend/tests/` (`test_scheduled_jobs.py`, `test_github_connect.py`), `frontend/src/components/Notifications.jsx`, `backend/.env.example`, plan files 05, 07, 08 and 09.

**Free limits (checked 2026-12-20)**

| Service | Limit | Expected use |
| --- | --- | --- |
| Render API | 512 MB, 0.1 CPU, 750 hours a month, sleeps after 15 minutes, about a minute to wake | 96 MB measured; one service can't pass 744 hours |
| Render workspace | 5 GB of traffic, 500 build minutes, 2 custom domains | Fits a small app; both domains are used up |
| Neon | 1 GB storage, 100 compute hours (400 real hours at the smallest size), 5 GB of traffic | Sleeps after 5 minutes without queries |
| Upstash | 500,000 commands a month, 250 MB, 1 database | Up to 300,000 when idle all month, plus about 6,600 per connected user. See `docs/system-design.md`. |
| Resend | 100 emails a day, 3,000 a month | Fits a small number of users |
| GitHub Actions | about 2,000 minutes a month for a private repo | About 800 runs, 1 to 2 minutes each |

**Key decisions**
- The worker asks Redis for jobs every 15 seconds and not every second, which would pass Upstash's limit. New jobs still start at once.
- Migrations run during the build and not at start, so waking up stays quick.
- `DATABASE_URL` and `ENCRYPTION_KEY` are accepted in the form the hosts produce them.
- The app now tells GitHub which callback address to use, so one GitHub App can serve both local and live.
- The notification list no longer refreshes in hidden tabs. A forgotten tab would keep Neon awake past its monthly hours.
- The scheduled jobs avoid the start of the hour, when GitHub delays or drops runs.
- Celery Beat stays for local use only.

**New settings:** `API_URL`, `CRON_SECRET`, `RUN_WORKER`.

**Packages added:** none.

**Not sure about**
- Disconnecting GitHub in one copy of the app (local or live) revokes the app's access for that person in both, because they share one GitHub App.
- GitHub can still drop a scheduled run. Hourly, daily and traffic jobs catch up on the next run. A dropped weekly email isn't sent again, but can be started by hand from the Actions tab.

## System design (asked for before deploying)
**Plan:** `docs/system-design.md` covers limits, GitHub usage, notifications, email, caching, data, monitoring and failures, with a list of changes. No code until it is approved.

**How it was measured:** the API ran in a container with Render's free size and a made-up database of 100 users and one year of history. The containers were removed afterwards.

**Correction:** the Upstash estimate in task 22 only counted an idle worker. Each connected user adds about 6,600 commands a month, so the free limit would be reached at about 30 to 55 users.

## Task 23 — Login limits
**Added:** at most 2 password checks at once, less memory for each, and limits per visitor on sign-up, login and codes.
**Files:** `backend/app/` (`security.py`, `visitors.py`, `ratelimit.py`, `main.py`, `config.py`, `routers/auth.py`, `services/auth.py`, `services/account.py`), `backend/tests/test_visitor_limits.py`, error texts on the login, sign-up, reset and delete forms, `render.yaml`.

**Checks:** pytest 230 passed, ruff, mypy and `npm run lint` clean. At Render's free size, 12 logins at once now finish in 0.8 to 4.2 seconds. Before, all 12 passed 40 seconds.

**Each file's job**
- `backend/app/visitors.py`: works out who the visitor is and applies a limit.
- `backend/app/security.py`: hashes passwords, two at a time.

**Key decisions**
- Argon2 now uses 19 MB and 2 passes, OWASP's lowest setting. Old passwords still work and are updated at the next login, which logs out that user's other devices once.
- When the server is busy for over 10 seconds, the form says so, and it doesn't count as a wrong password.
- Limits per hour: 5 sign-ups, 5 password resets, 10 new codes. Per 15 minutes: 30 logins and 30 code attempts.
- The visitor's address comes from the `cf-connecting-ip` header on the live site. Render's traffic passes through Cloudflare, which sets it. A header like `x-forwarded-for` can be faked.
- If there is no usable address, the limit is skipped. The other choice would put all visitors under one limit.

**New setting:** `CLIENT_IP_HEADER`, live site only.

**Not sure about**
- Whether Render passes `cf-connecting-ip` on. This must be checked on the live site. The log says "Visitor limits are off" if it doesn't.

## Tasks 24 and 25 — Email outbox and one job for all due work
**Why together:** both replace the same old jobs, and one new job runs both.
**Added:** emails are saved before they are sent, with a daily budget. A table lists what is due for each user, and one job works through it.
**Files:** `backend/app/` (`services/emails.py`, `services/work.py`, `jobs.py`, `celery_app.py`, `models.py`, `config.py`, `mailer.py`, `routers/auth.py`, `routers/github.py`, `routers/jobs.py`, `services/auth.py`, `services/alerts.py`, `services/weekly.py`, `services/traffic.py`, `services/github.py`), one migration, `backend/tests/` (`test_emails.py`, `test_work.py`, `test_jobs.py` and others), `.github/workflows/scheduled-jobs.yml`.

**Checks:** pytest 253 passed, ruff and mypy clean. The real worker checked the connected account and saved traffic for all 14 repos. In a container at Render's size, a sign-up made while email was down succeeded, and the code arrived about 55 seconds later.

**Each file's job**
- `backend/app/services/emails.py`: saves emails, sends them within the daily limit, and decides when to try again.
- `backend/app/services/work.py`: what is due, for whom, and when the next turn is.
- `backend/app/jobs.py`: the one job. It works for about 20 seconds per part, then goes to the back of the queue if there is more.

**Key decisions**
- Codes are sent straight from the API after the answer, not through the queue. They never wait behind other work, and sign-up works even if Redis' queue is down. This is better than "codes first in the queue" in the design.
- One hourly start does everything, so the separate daily and weekly schedules are gone. A missed run is caught up by the next, weekly emails included.
- New users get their first check and traffic about 2 minutes after connecting, and not after up to a day.
- When the daily limit is used up, sign-up and password reset say so. The message is the same whether or not the account exists.
- Email text is encrypted while it waits and removed once sent, because it can hold a code and the database is backed up.
- Celery's own retries now only cover an outage of the database or Redis. NFR4's three retries are in `work.py`.

**Bug found while checking:** while one sender held an email, the job saw it as due and restarted itself over and over (624 Redis commands in one run). It now waits at least 5 seconds.

**Tests changed on purpose:** sign-up used to fail with 503 when email was down. It now succeeds and the code follows. The tests for the old per-user jobs were replaced.

**New settings:** `EMAIL_DAILY_LIMIT` (100) and `EMAIL_CODE_RESERVE` (20), both optional.

**Packages added:** none.

**Not sure about**
- Resend doesn't say which SMTP code it returns at its limit. The app counts its own emails and also looks for the word "quota".

## Task 26 — Followers by GitHub id, large accounts, lost access
**Added:** followers are matched by GitHub's permanent id, unfollows are confirmed, large accounts are tracked less often, and lost access stops tracking and tells the user.
**Files:** `backend/app/` (`models.py`, `schemas.py`, `routers/github.py`, `services/checks.py`, `services/github.py`, `services/work.py`, `services/charts.py`, `services/weekly.py`), one migration, `backend/tests/` (`test_followers.py`, `fake_github.py` and others), `frontend/src/` (`pages/Settings.jsx`, `components/Dashboard.jsx`).

**Checks:** pytest 272 passed, ruff, mypy and `npm run lint` clean. Against real GitHub (rolled back): the first check added ids without reporting anyone, a real follower left out of the list was not reported, and an account that doesn't follow was.

**Key decisions**
- Up to 5,000 followers: names every hour. Up to 50,000: names once a day, the total every hour. Above that: the total only.
- When 20 or fewer people are missing, GitHub is asked about each one. When more are missing, they are only reported if they are still missing at the next check.
- Access counts as lost after four refused checks in a row, about 70 seconds. An outage on GitHub's side doesn't count.
- When access is lost, all scheduled work for that user stops. Reconnecting starts it again, and changes from the time in between are found.
- Connecting a different GitHub account is now refused with an explanation. It used to mix the two accounts' history.

**Left out of the design:** `If-None-Match` requests. They would need every page saved to work, and the largest account checked hourly only uses 1% of its limit.

**Packages added:** none.

## Task 27 — Grouped notifications and one email a day
**Added:** one notification per day, type and repo that grows during the day, one alert email a day by default, and the rules that keep small back-and-forth changes quiet.
**Files:** `backend/app/` (`services/changes.py`, `services/alerts.py`, `services/weekly.py`, `services/work.py`, `services/checks.py`, `services/repos.py`, `models.py`, `schemas.py`), one migration, `backend/tests/` (`test_alerts.py`, `test_notifications.py`, `test_weekly.py`, `test_work.py`), `frontend/src/components/` (`Notifications.jsx`, `AlertSettings.jsx`).

**Checks:** pytest 297 passed, ruff, mypy, `npm run lint` and the build clean. The migration was run up and down on old-format data, which came back the same. The real worker and the page were checked with the connected account.

**Each file's job**
- `backend/app/services/changes.py`: works out what changed between two moments from the saved events, and puts it into words.
- `backend/app/services/alerts.py`: turns that into notifications and emails, following the user's settings.

**Key decisions**
- Alerts are now computed from the saved events and not from the result of each check. The app, the daily email and the weekly email share one calculation, so cancelling out works everywhere.
- Notifications for the last three days are recomputed at each check, because an unfollow only counts a day later.
- A notification becomes unread again when its number grows, not when it shrinks. It disappears when the change is undone.
- Someone who follows and leaves on the same day is not shown at all. If the daily email went out in between, that email did name them.
- "As it happens" emails stop after 4 a day. Later changes go into the next day's first email.
- An unsent alert email is merged into the next one. On Mondays the day's changes are part of the weekly email.
- Turning an alert type on can show its changes from the last three days.

**Tests changed on purpose:** the old tests expected one notification per follower, an email at every check, and unfollows at once. The approved design replaces those rules.

**Not sure about**
- If the site is updated before the API, old and new formats can meet for a moment and the page stays blank until a reload. An error screen for this belongs in the redesign.
- `notifications.emailed_at` is no longer used. The column stays, because removing it deletes data.

**Packages added:** none.

## Task 28 — Nightly encrypted backup
**Added:** a nightly copy of the database, encrypted and uploaded to Cloudflare R2, and a script that puts one back.
**Files:** `scripts/backup.sh`, `scripts/restore.sh`, `.github/workflows/backup.yml`, `frontend/src/components/DeleteAccount.jsx`, `docs/system-design.md`.

**Checks:** a migrated database with 500 fake users was copied, encrypted and restored into an empty one. Every row came back. The only difference was how Postgres spells the CHECK rules, which mean the same. A wrong passphrase, a database that isn't empty and an unreachable database are all refused, without showing the address. `npm run lint` is clean.

**Not tested yet:** the upload to R2 itself, because the bucket doesn't exist. The test used a stand-in. The workflow must be run once by hand after the setup, and one real copy restored before launch.

**Key decisions**
- Error details are hidden, because the logs of a public repo are public.
- The copy is checked for the users table before it is uploaded, so an empty file doesn't count as a backup.
- The bucket deletes copies after 14 days by itself. The workflow never deletes anything.
- Copying runs in the `postgres:17` image, because GitHub's machines can have an older version than Neon.

**Values needed:** GitHub secrets `BACKUP_DATABASE_URL`, `BACKUP_PASSPHRASE`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, and the GitHub variable `R2_BUCKET`. None of them go in `.env`.

**To restore:** download a file from the bucket, set `RESTORE_DATABASE_URL` and `BACKUP_PASSPHRASE`, and run `bash scripts/restore.sh <file>`.

**Not sure about**
- GitHub turns off schedules in public repos after 60 days without activity. The hourly checks and the backups would both stop. The uptime monitor on `/health/jobs` notices the first within 3 hours.

**Packages added:** none.

## Before going public — Commit emails and the hourly schedule
**Changed:** all commits now use the GitHub no-reply address. The user asked for this rewrite, as an exception to the rule against rewriting history. Files, dates, messages and commit counts are the same on all 27 branches.
**Bug fixed:** `.github/workflows/scheduled-jobs.yml` was not valid YAML, because an unquoted line contained `: `. GitHub refused it on every push, so the hourly checks would never have started. Both workflow files are now checked with a YAML parser.
**Not sure about**
- Pull request 1 keeps the old commits on GitHub, whatever is pushed. A new repo is the sure way to leave them behind.

## Task 29 — Redesign
**Plan:** build the approved design: one menu on every page, one large traffic chart that marks the 14 days GitHub still has, a repo table, settings in three sections, and one layout for the sign-up pages. Clear loading, empty and error states.
**Files:** all of `frontend/src/`, `frontend/stylelint.config.js`, `frontend/package.json`, `backend/app/services/charts.py`, `backend/tests/test_charts.py`, `CLAUDE.md`.

**Checks:** pytest 297 passed, ruff, mypy, `npm run lint` and the build clean. All nine pages were opened at 360, 768 and 1280 px with example data: nothing scrolls sideways, and the axe accessibility scan finds nothing. Keyboard use, slow server, failed loading, empty accounts and a crashing page were tested in Chrome. On the real API: sign up, confirm, log in, change a setting, log out and delete the account.

**Each file's job** (in `frontend/src/`)
- `components/AppLayout.jsx`, `Header.jsx`: the menu around every signed-in page. `AuthLayout.jsx`: the split page around sign-up, login and codes.
- `components/TrafficChart.jsx`: the bar chart with the gold 14-day area. `HistoryChart.jsx`: the line chart. `ChartTable.jsx`: the table under both.
- `components/ChartSection.jsx`, `TrafficSection.jsx`: title, switch and the loading, empty and error states around a chart.
- `components/Loading.jsx`, `LoadError.jsx`, `SlowNotice.jsx`, `ErrorBoundary.jsx`: the four states every page shares.
- `components/Referrers.jsx`, `Segmented.jsx`: the visitor sources table and the Views/Clones switch.
- `pages/Overview.jsx`: replaces `Home.jsx` and `Dashboard.jsx`.
- `useNotifications.js`, `useMediaQuery.js`, `usePageTitle.js`, `format.js`, `chartStyle.js`: shared logic, dates and chart colours.

**Key decisions**
- `/dashboard/summary` now returns 90 days of traffic instead of 30, because the approved design shows 90. The response has the same fields. The dashboard test was changed on purpose for this.
- Notifications are loaded once for the whole app, so the phone menu can show the unread count. The list itself is only on the overview.
- Days without a reading are left empty in the traffic chart, so gaps are visible. On a phone the overview shows 40 days.
- "Import repos" is now called "Refresh", as in the design.
- Alert settings are no longer locked while saving, because that lost the keyboard position. A failed save puts the old value back.
- A page that breaks shows a message and keeps the menu. This also covers the old and new formats meeting during a deploy (task 27).

**Different from the design**
- The section links in Settings don't mark the current section. That would need code that follows scrolling.

**Packages added:** `@fontsource-variable/atkinson-hyperlegible-next` (the font, served from our own site), `stylelint`, `stylelint-config-standard`, and `stylelint-config-recess-order` for the order of CSS properties.

## Task 30 — GitHub details and avatars
**Plan:** save name, bio, location, company, website and GitHub join date when GitHub is connected, refresh them at every check, and return them from `/github`. Notifications return an avatar link for every follower they name. The repo list returns the saved views.
**Files:** `backend/app/models.py`, `schemas.py`, `services/github.py`, `services/checks.py`, `services/notifications.py`, `services/repos.py`, `routers/github.py`, `routers/notifications.py`, one migration, `backend/tests/test_profile.py`, `tests/fake_github.py`.

**Checks:** 13 new tests; pytest 310 passed, ruff and mypy clean. The migration ran on the development database.
**Key decisions**
- The avatar link is built from the GitHub user id, not saved. It never goes out of date, and it works for accounts connected before this change.
- The hourly check already read `/user` for the follower total, so refreshing the profile needs no extra request.
- Notifications keep only names. The avatars are looked up in `follower_events` when they are read, so old notifications get them too.
- The website field on GitHub accepts any text. Only `http` and `https` links are kept, so a `javascript:` link can't reach the page.
- Views in the repo list are empty, not 0, when no traffic was ever saved.

**Packages added:** none.

## Task 31 — Change email and password
**Plan:** two endpoints for the email (ask for a code at the new address, then confirm it) and one for the password. Both ask for the current password. The old address gets a notice when the email changes.
**Files:** `backend/app/services/account.py`, `services/auth.py`, `services/emails.py`, `routers/account.py`, `routers/auth.py`, `models.py`, `schemas.py`, one migration, `backend/tests/test_change_email.py`, `test_change_password.py`, `conftest.py`.

**Checks:** 19 new tests; pytest 329 passed, ruff and mypy clean. The migration was tested up and down on the development database.
**Key decisions**
- FR20 said the email can't be changed. The approved settings design asks for it, so FR20 is replaced, and FR23 is new for the password.
- The new address is saved with its code in `auth_tokens`. The account keeps the old email until the code is entered.
- Changing the email cancels every open code, because a reset code in the old inbox would still open the account.
- Wrong passwords here count together with failed logins, as for deleting the account. The check now lives in one place, `auth.check_password`.
- Changing the password logs out every other browser. This one gets a new cookie.
- `emails.to_address` is only filled when an email must go somewhere other than the user's current address.
- `tests/conftest.py` changed only so the fake outbox knows the new address field.

**Packages added:** none.

## Task 32 — Inbox design
**Plan:** build direction A (Inbox) page by page, with the wall of days from direction B on the repo page. Dark graphite, apricot and the Onest font. One colour rule everywhere: apricot is kept only here, green is still on GitHub.
**Files:** all of `frontend/src/`. The one stylesheet is split by page into `index.css` (variables and shared parts), `layout.css`, `overview.css`, `repo.css`, `account.css` and `auth.css`.

**Built**
- `AppLayout`: the shell. It loads notifications, the GitHub connection, the user and the repos once and shares them with every page. `Sidebar`, `MainNav` and `AvatarMenu` are its parts; phones get a bottom bar.
- `Overview`: list of changes on the left, detail on the right, chosen with `/?change=ID`. `ChangeList` has the list and its keys (J, K, E), `ChangeDetail` one change, `Summary` the totals. `ChangeText` and `ChangeMark` write a change and draw its avatars or icon.
- `Wall`: the last 91 days of one repo as squares. The last two columns are the 14 days GitHub still has.
- `TrafficChart`: splits at the same 14 days. `HistoryChart`: can mark one day.
- `Profile`, `Settings` with `AccountSettings`, `AlertSettings`, `GithubSettings`, `DangerZone` (`DisconnectGithub`, `DeleteAccount`). `AccountForm` is their shared form.
- `AuthLayout`: sign-up and login pages with a picture of the day squares. It is decoration, not real data.
- Removed `Header` and `Notifications`; the new shell and `ChangeList` replace them.

**Decisions**
- Squares are ranked against each other in four equal groups, so one very busy day does not make all other days look the same. Brighter means more views.
- The repo page loads a year of traffic once. The range select only filters it.
- Notifications store three names at most, so the detail shows those and links to GitHub for the rest.
- `/settings?github=...` from GitHub opens the Connected GitHub tab. The notifications tab is at `/settings/alerts`: a backend test looks for the name "cat" in emails, and "notifications" contains it.
- Email links now open the right settings tab.
- Limits for changing the email are counted per email, not per user ID. Tests and the dev app share Redis, so the same ID in both used the same counter.

**Packages:** added `lucide-react` (icons) and `@fontsource-variable/onest` (font); removed `@fontsource-variable/atkinson-hyperlegible-next`.

**Checked:** every page at 360, 768 and 1280 px with an accessibility scan; loading, empty, error and stopped states; keyboard use; sign-up, email change, password change and deletion against the real API with a throwaway account.

**Not checked:** the pages with a real connected GitHub account.

## Task 33a — Themes
**Plan:** `users` gets `theme` and `accent`, `/auth/me` returns them and `PATCH /settings/appearance` changes them. All colours become variables that depend on the theme and the accent. A small script sets both before the page draws, so nothing flashes.
**Files:** `backend/app/models.py`, `schemas.py`, `routers/settings.py`, one migration, `backend/tests/test_appearance.py`; `frontend/public/theme.js`, `frontend/src/appearance.js`, `components/AppearanceSettings.jsx`, all stylesheets, `chartStyle.js` and the charts.

## Task 33b — Layout
**Plan:** every page fills the window and ends with a footer. Settings joins the menu, the repo list leaves the sidebar, unknown addresses get a 404 page, and links to other sites open in a new tab.
**Files:** `frontend/src/site.js`, `components/Footer.jsx`, `ExternalLink.jsx`, `pages/NotFound.jsx`, `AppLayout.jsx`, `Sidebar.jsx` (removed), `MainNav.jsx`, `AuthLayout.jsx`, stylesheets.

**Built (33a and 33b)**
- `public/theme.js` runs before the page draws and sets the theme from this browser's storage. `appearance.js` holds the choice and follows the system. `useSavedAppearance.js` takes the choice from the account and saves changes to it.
- `site.js` lists every footer link. A link without an address is hidden, and so is a group without links. The source links, Contact, LinkedIn and X wait there for their addresses.
- `Footer`, `ExternalLink` (new tab, no opener, no referrer), `NotFound`, `AppearanceSettings`.
- `Sidebar` is removed. It only held the menu once the repo list was gone.

**Decisions**
- The account's choice wins over the browser's after login. Logged-out visitors keep theirs in the browser.
- `theme.js` is a file and not inline code, so a strict Content-Security-Policy can allow it.
- Each accent has a text colour, a fill for buttons and a colour for chart marks. Light apricot needs all three: the apricot itself is too pale to read on white.
- The overview scrolls as one page. The detail stays in view while the list moves, so J and K still work in a long list.
- `motion.css` is loaded last. The old rule for reduced motion was weaker than the class rules, so animations still ran for people who turned them off.

**Tests changed:** `test_migrations.py` and `test_signup.py` list the exact columns and fields of a user, which now include `theme` and `accent`.

**Checked:** 12 pages at 360, 768 and 1280 px in light and dark, all accents at 1280 px, with an accessibility scan; choice kept across browsers, before the app loads, by keyboard and when saving fails; 404 page; new tabs.

**Packages added:** none.

## Task 35 — Security fixes from the audit
**Plan:** close the approved gaps: headers, origin check, request limit, stronger passwords, sessions on the server, cleanup of old rows, checks on every push.
**Files:** `backend/app/protection.py` (headers, origin check, request limit), `services/sessions.py`, `services/breaches.py`, `services/cleanup.py`, one migration, `render.yaml` (headers of the website), `.github/workflows/checks.yml`, `.github/dependabot.yml`, `frontend/src/errorFor.js`, and four new test files.

**Decisions**
- Each login is a row in `login_sessions`. The cookie holds a random id and the table only its hash, so a copy of the database opens no session. Everyone is logged out once by this change.
- Changing the password or email ends every session and starts a new one for this browser. Logging out ends only the session of that browser.
- Leaked passwords are looked up at Pwned Passwords. It gets 5 characters of the SHA-1 hash, never the password. If the service is down, the password is accepted.
- A refused leaked password uses up neither the reset code nor an attempt.
- The request limit is 300 a minute per visitor and counts in memory. Counting in Redis would use up the free plan, and there is only one server.
- The origin check lets requests without an `Origin` header through. Browsers always send it for changes; the hourly GitHub job doesn't.
- The website's content policy allows no inline scripts or styles. Images may come from any `https` address, because READMEs contain them.
- Old rows are deleted in the hourly run. `docs/system-design.md` also plans to thin out referrers after 90 days. That isn't built, because it deletes history a user might want.
- The checks use bandit from medium severity. Its two low findings are an empty default value and a GitHub address.
- The sign-up form still says when an email has an account, as agreed.

**New setting:** `API_DOCS=true` shows `/docs`. It is off by default, also in development, until it is added to `.env`.

**Packages added:** none in the app. bandit and pip-audit are installed only by the checks workflow.

## Task 33c — Toasts and Refresh
**Plan:** Refresh runs the same check as every hour, followers included, and reports what it found. Results and errors show as a toast on any page. The repos page says when the last check ran and when the next one is.
**Files:** `backend/app/services/repos.py`, `checks.py`, `routers/repos.py`, `routers/github.py`, `schemas.py`, `backend/tests/test_refresh.py`; `frontend/src/toast.js`, `components/Toast.jsx`, `useRefresh.js`, `components/TimeAgo.jsx`, `Repos.jsx`, `AppLayout.jsx`, `AlertSettings.jsx`, `useSavedAppearance.js`, `Loading.jsx`, stylesheets.

**Decisions**
- Refresh used to read only the repos. It now runs `check_account`, so followers count too. The functions that save repos moved to `checks.py`, which is the only place that uses them.
- A refresh may use the last 500 requests of GitHub's hourly allowance. Hourly checks still leave them alone.
- The result is kept in Redis for 10 minutes. `GET /repos/import` returns it, so the page doesn't load the whole repo list every 2 seconds.
- One toast at a time. It goes away after 6 seconds, but not while it has focus or the pointer is on it. An error with **Try again** stays until it is dismissed.
- The next check is rounded to the hour, because the hourly job can start some minutes late.
- A lost follower is still reported a day later, so a refresh can say "No changes" right after someone unfollows. That is the rule for all alerts.

**Tests changed:** `test_charts.py` clears the follower count that connecting now saves, because its tests add their own.

**Checked:** changes, no changes, failure with retry, the limit and saving at 360 and 1280 px, by keyboard and with an accessibility scan.

**Packages added:** none.

## Task 33d — Repos page
**Plan:** each repo shows its language with GitHub's color, stars, forks, views of the last 30 days as a small chart, and its last push. Search, a language filter and sorting work in the browser on the loaded list.
**Files:** `backend/app/models.py`, one migration, `services/github.py`, `checks.py`, `repos.py`, `schemas.py`, `tests/test_repo_list.py`; `frontend/src/pages/Repos.jsx`, `components/RepoRow.jsx`, `Sparkline.jsx`, `languageColors.json`, `repo.css`.

**Decisions**
- `GET /repos` returns one number per day for 30 days instead of a 90-day total. A day that wasn't saved is empty, so the line starts where tracking started.
- Each small chart has its own scale. The number under it is what sorting uses.
- Search, filter and sort are in the address, so going back from a repo shows the same list. The page keeps its own copy too: two quick changes overwrote each other when only the address held them.
- "Updated" is the last push. It stays empty until the next check has read it.
- `languageColors.json` comes from the `languages.yml` file of GitHub Linguist (MIT license).

**Tests changed:** the 90-day views test in `test_profile.py` moved to `test_repo_list.py` for 30 days.

**Checked:** every control, no match, loading, empty and error at 360 and 1280 px; both themes at three widths with an accessibility scan.

**Packages added:** none.

## Task 33e — Charts and day details
**Plan:** counts start at 0, and a chart with one day says when tracking started. Selecting a day in the overview chart shows its total and the traffic of each repo. On a phone this opens as a bottom sheet with the chart still in view.
**Files:** `backend/app/services/charts.py`, `routers/charts.py`, `schemas.py`, `tests/test_day_traffic.py`; `frontend/src/components/DayDetail.jsx`, `TrafficChart.jsx`, `TrafficSection.jsx`, `ChartSection.jsx`, `HistoryChart.jsx`, `Summary.jsx`, `Wall.jsx`, `pages/Repo.jsx`, `overview.css`.

**Decisions**
- `DayDetail` sits under the chart on wide screens and is a bottom sheet below 768 px. Opening it scrolls the chart to the top, and the sheet takes the rest of the screen, so both stay in view. It closes by dragging down, with the button or with Escape.
- The page behind the sheet stays usable, so another bar can be selected without closing it.
- The day comes from the pointer position, not from the chart library. The library only reports a day it is hovering over, which a tap never does.
- The chart is one keyboard stop that works like a slider: arrows move a day, Page Up and Page Down a week, Home and End go to the ends.
- The day is in the address of both pages. Going back from a repo shows the same day.
- Repos without traffic that day are left out.
- `HistoryChart` starts at 0 too, so a small change no longer looks like a big one.

**Checked:** pointer, touch and keyboard; sheet at 640, 780 and 844 px height; loading, failure and one day of data; both themes at three widths with an accessibility scan.

**Packages added:** none.

## Task 33f — Landing page and public pages

**Plan:** a landing page at `/` for visitors who aren't logged in, plus privacy, terms, changelog and status pages. Frontend only.

**Files**
- `session.js`: remembers in the browser that someone is logged in, so `/` can show the right page without waiting for the server. It's only a hint. The login itself is still the cookie.
- `Landing.jsx`, `landing.css`: the landing page from the approved preview. `/features` always shows it, also when logged in.
- `PublicHeader.jsx`, `PublicPage.jsx`: header and frame for the public pages and the 404 page.
- `ExampleWall.jsx`: the day squares, moved out of `AuthLayout.jsx` so both pages share them.
- `Privacy.jsx`, `Terms.jsx`, `Changelog.jsx`, `Status.jsx`: `Status` asks `/health` and `/health/jobs`.
- `assets/dashboard-*.webp`: pictures of the real overview with example data, one per theme and size.

**Decisions**
- Without the hint, the landing page asks `/auth/me` in the background and switches to the overview if there is a login.
- `SOURCE_URL` and `CONTACT_EMAIL` in `site.js` are null. Links that need them stay hidden until they are filled.
- The pictures must be taken again when the overview or the name changes.

**Packages:** none.

**Not sure about**
- Privacy and Terms need the owner's review. Privacy has no contact address yet, and it should have one before launch.
- Privacy says the server is in the United States (Render, Virginia). The Neon and Upstash regions aren't chosen yet, so check the sentence at deploy.
- Both pages promise an email before important changes. There is no tool to send one to everyone yet.

## Task 33g — Texts

**Plan:** read every text in the app and the emails against the Vercel and Microsoft writing guides and fix what breaks them. Touches the texts in `frontend/src` and the date in `weekly.py`.

**Changed**
- Curly quotes, contractions, commas in lists of three, no "please", American spelling.
- "Sign up" is now the name everywhere. Before, the landing page said "Sign up" and the page itself "Create an account".
- The weekly email writes dates like the app does: "Dec 14 to Dec 20, 2026". Its test expects the new form.

**Left as it is:** the sign-up message for an email that already has an account, as decided in the audit. Error texts of the API that no page shows.

## Task 38a — Design tokens

**Plan:** move every colour, shadow and duration into `tokens.css` and let stylelint refuse them anywhere else. No visible change to colours. Later steps of task 38 add their tokens to the same file.

**Files**
- `tokens.css`: all tokens, loaded first. The colours came from the top of `index.css`.
- `stylelint.config.js`: refuses hex and named colours, colour functions, drop shadows, blur and times outside `tokens.css`. Rings such as `0 0 0 2px` stay allowed, because their colour is a token anyway.
- `docs/ui-review.md`: the owner's review. Tasks 38b to 38g come from it.
- `09-dev-setup.md`: restart the worker and beat after backend changes.

**Decisions**
- Seven different durations became three: `--quick`, `--smooth` and `--draw`. The loading animation has its own.
- Toasts and the account menu share one shadow, so the toast's is slightly larger than before.

**Profile without a name:** the worker had been started before the profile code existed, and Celery doesn't reload code. Its hourly checks ran without saving the profile. A refresh, which runs in the API, filled it. No code was wrong.

**Packages:** none.

## Task 38b — First fixes from the review

**Plan:** the seven items the owner put first, one commit each. Touches the account menu, toasts, account forms, day wall, page width and README text. Frontend only.

**What changed and why**
- **Account menu:** its background was solid, but almost the same grey as the page. It now has its own `--popover` surface, line and shadow.
- **Toasts:** they show over the middle of the top bar. The top right was the plan, but there a toast covers the Refresh button that started it.
- **Autofill:** every form with a password starts with a hidden, readonly username field, so password managers fill the right account. "New email" has autofill off. Chrome may still fill in "Your password", which can't be sent without a new email.
- **Day wall:** 13 calendar weeks from Monday to Sunday. Days after today aren't drawn. A day after the last saved one shows "Not read yet" while GitHub can still report it, and "Not saved" after that.
- **Wall contrast:** saved squares have a border with 3:1 contrast in both themes. The border is needed because light apricot reaches only 3.7:1 at full strength. In dark mode the fills start at 3:1 too.
- **Width:** `--page` (80rem) is as wide as the overview's list and chart together. `scrollbar-gutter: stable` keeps the layout still.
- **README:** headings go down two levels, but not below h6.

**Packages:** none.

## Task 38c — Second list from the review

**Plan:** the second list of the review plus its small polish items, one commit each. Touches the repo list, charts, phone overview, 404 page, landing page and login pages. Frontend only.

**Files**
- `ExamplePreview.jsx`: the overview in the landing hero, drawn with HTML and the colour tokens. It replaces four pictures (270 kB) that were always apricot.
- `RepoRow.jsx`, `RecentViews.jsx`: fixed columns, so a missing language leaves a gap. The small chart has a baseline, and 0 views sit on it.
- `NotFound.jsx`: two versions, inside the app when logged in and as a public page when not.

**Decisions**
- "Last 90 days" keeps its axis at the first saved day and says "Saved since Dec 6". An axis over the full range would be mostly empty at first.
- "Only here" sits at the left edge of the chart when there are only a few such days. The dashed line then stops below it.
- On phones the overview starts with the five newest changes, then the chart. "Show older" opens the rest.
- The questions open smoothly in browsers that support `::details-content`. Others open them at once.
- Light graphite is a slate blue now, because the old one looked like the black of a selected option.
- The login pages fit on one screen on desktop. On a phone they are still up to about 110 px too tall, because of the footer, which task 38e rebuilds.

**Profile sync:** no code change. See task 38a for the cause.

**Packages:** none.

**Failed GitHub check:** main was green. The failure was on Dependabot's branch for SQLAlchemy 2.1, whose stricter types gave three mypy errors. `KnownFollower` in `checks.py` now names the columns instead of using a raw row, which passes with 2.0 and 2.1. All tests pass with both. "Scheduled jobs" fails because the app isn't deployed, so it has no address to call.

## Task 38h — Profile stats

**Plan:** show followers, following, public repos, and the joined date on the profile page. One migration adds `following` and `public_repos` to `github_accounts`. Touches the GitHub service, models, schema, router, `Profile.jsx`, and a shared `Figure.jsx`.

**Files**
- `Figure.jsx`: one number with its label, moved out of `Summary.jsx` so both pages share it.
- `github.py`: `get_profile` reads the two extra numbers from the same `/user` reply, so there are no extra requests.
- `a6d3b8f15c92_add_profile_stats.py`: the two new columns, empty until the next check.

**Decisions**
- Followers come from the daily follower counts, which are already saved. The joined date was saved too, as "On GitHub since", and moved into the row of numbers.
- A reply without `following` or `public_repos` doesn't stop someone from connecting GitHub. The page shows a dash.
- The Celery worker needs a restart to save the new numbers.

**Packages:** none.

## Task 38d — Surfaces and sticky header

**Plan:** separate colour tokens for the page, sidebar, cards, and popovers. Sections become cards with a divider under the heading, the sidebar gets its own surface and an accent pill, and the top bar turns blurred once the page scrolls. Touches `tokens.css`, `layout.css`, the page styles, and a small `useStickyHeader.js`. Frontend only.

**Files**
- `tokens.css`: `--card`, `--card-line`, `--side-line`, `--shadow-card`, `--tint` (the accent pill), and `--bar` and `--bar-blur` (the scrolled header).
- `index.css`: `.card`, used by every section, the numbers, the repo list, and the profile details.
- `useStickyHeader.js`: marks the header as scrolled or hidden. The styles do the rest, so without JavaScript the header stays visible.

**Decisions**
- The light page went one step darker, so white cards stand out. Dark cards are lighter than the page and have no shadow.
- `--surface` holds the colour behind an element, so the day squares and the rings around avatars match the card they sit on.
- On phones the header stays visible while it has keyboard focus or its menu is open.
- The public pages use the same header behaviour.
- Recharts drops an area whose edge is outside the chart by a rounding error, so at some widths the "Only here" labels ended up in the corner. `ifOverflow="visible"` stops that. This bug was older than this task.
- Opening a day on a phone scrolls to the chart instead of the section, because the card heading took too much room.
- The change list on the overview isn't a card. It's a column of its own next to the cards.

**Packages:** none.

## Task 38e — Popovers, theme button, tooltips, footer

**Plan:** one `Popover.jsx` for the account menu and the new theme button, `IconButton.jsx` with a tooltip for icon-only buttons, and a rebuilt footer. Touches those components, `Footer.jsx`, `AvatarMenu.jsx`, `Wall.jsx`, `DayDetail.jsx`, and new `popover.css`. Frontend only.

**Files**
- `Popover.jsx`: button, panel, focus, keys, and closing. `AvatarMenu.jsx` and `ThemeMenu.jsx` only list their items.
- `useTooltip.js`, `IconButton.jsx`: the tooltip of icon-only buttons. It shows on hover and keyboard focus, and Escape hides it.
- `Mark.jsx`: nine day squares as a temporary logo until the app has a name.
- `Footer.jsx`: rebuilt. The login pages use a short version, so they fit on one screen.
- `.fold` in `index.css`: the smooth opening, shared by the questions and the footer groups.

**Decisions**
- Both menus use the `menu` role. Arrow keys and Tab move through the items and wrap around, so focus stays inside.
- Escape in a menu doesn't reach the page, so it doesn't also close the selected day.
- Log out keeps the menu open until it worked, so an error has a place to show.
- Tooltips repeat the button's label, so they are hidden from screen readers.
- Between 768 and 1088 px the sidebar only shows icons, and the page names appear as tooltips.

**Packages:** none.

## Task 38f — Motion and feedback

**Plan:** undo for "Mark as read" (the PATCH endpoint takes an optional `read`), stacked toasts with a progress bar, a spinner and tick in buttons, a shimmer on loading shapes, staggered lists, counting numbers, charts that draw in, a fade between pages, and a star burst at 10, 50, and 100 stars. Touches the notifications router and service, `toast.js`, `Toast.jsx`, `motion.css`, and small hooks.

**Files**
- `toast.js`, `Toast.jsx`: up to three messages. Older ones sit behind the newest, and the stack opens on hover or keyboard focus.
- `BusyButton.jsx`: a button with a spinner while it works and a tick when it worked.
- `DrawIn.jsx`: starts a chart's drawing when it is first on screen.
- `useCountUp.js`: numbers count up once, when they first load.
- `useFadedLocation.js`: shows the next page inside a View Transition.
- `useMilestones.js`, `StarBurst.jsx`: the message and burst at 10, 50, and 100 stars.
- `motion.css`: the animations, and the rule that turns all of them off for people who ask for less motion.

**Decisions**
- `PATCH /notifications/{id}` takes an optional `read`. Without a body it still marks as read, so nothing older breaks.
- A message with "Try again" stays until it is closed. The others leave after 6 seconds, and wait while someone points at them.
- Only the page content fades. A fading page would swallow clicks on the sidebar for a moment.
- Browsers without View Transitions change pages at once.
- Milestones are remembered in the browser. A repo it hasn't seen before never bursts, so the first import stays quiet.
- Charts draw with CSS, not with Recharts' own animation, so the reduced motion rule covers them.

**Packages:** none.

**Not sure about:** a new browser can miss a milestone that was reached before its first visit. The new stars still show in the list of changes.

## Task 38g — Search, shortcuts, and small extras

**Plan:** a search dialog on Ctrl+K, a list of shortcuts on `?`, a button that shows the password, a copy button on README code, and our own chart tooltip. Touches the header, `Field.jsx`, `Readme.jsx`, and both charts.

**Files**
- `Commands.jsx`: the search button in the header, and the Ctrl+K and `?` keys.
- `Palette.jsx`, `Shortcuts.jsx`: the search and the list of shortcuts. `Dialog.jsx` is the frame of both.
- `places.js`: the pages and the settings tabs, shared by the navigation, the settings page, and the search.
- `keys.js`: when a page shortcut must rest, for example while someone types.
- `ChartTip.jsx`: the chart tooltip, such as "5 views · Thu, Dec 17". Other years show the year too.
- `Field.jsx`: every password field got a show and hide button.
- `Readme.jsx`: adds a copy button to each code block after the README is cleaned.

**Decisions**
- The dialogs use the browser's own `<dialog>`, which holds the focus, closes on Escape, and returns the focus.
- The search follows the combobox pattern: the focus stays in the field, and the arrow keys move the selection.
- Results are links, so they can be opened in a new tab.
- The search button is visible for people without a keyboard, and it also leads to the shortcuts.
- The copy button sits beside the code, so it never covers a long line.

**Fixed on the way**
- J, K, and E moved the list behind an open account menu, because they looked for a class name that is gone since 38e.
- The header and the repo rows no longer overflow at 320 px.

**Packages:** none.

## Links and schedules before the deploy

- X is gone from `site.js`. The footer keeps GitHub and LinkedIn.
- The "Scheduled jobs" and "Nightly backup" workflows are turned off on GitHub until the deploy, because they have no live site to reach. The files stay as they are. Task 22 turns them back on.
- The app's name and the contact address still have placeholders: the name "GitHub Tracker", and `CONTACT_EMAIL` in `site.js`, which hides the Contact link while it is empty.
