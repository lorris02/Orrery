# Orrery

GitHub deletes your repo traffic after 14 days, and it doesn't tell you when someone unfollows you or takes back a star. Orrery saves the traffic and tells you about the rest.

It's live at https://orrery.jonathanilori.com.

![Overview page with a chart of daily views. Days GitHub has already deleted are orange, days it still has are green.](docs/images/overview.png)

Orange bars are days GitHub has already deleted. Green ones are still on GitHub.

## What it does

- Saves views and clones for each repo every day and keeps them.
- Checks followers and stars every hour and shows who came and who left. For forks it only tracks the number.
- Shows changes in the app. It can also email them, right away or once a day, and send a weekly summary.
- Only reads from GitHub. It can't change your repos or your account.

Traffic only works for repos where you install the GitHub App, and it starts with the 14 days GitHub still has. Older days are already gone.

![Repos page in the dark theme, with stars, forks and a small views chart for each repo.](docs/images/repos-dark.png)

The screenshots use made-up data.

## Built with

The API is Python with FastAPI, PostgreSQL and SQLAlchemy. Celery and Redis run the hourly and daily checks. The website is React with Vite, and the charts use Recharts. The [docs](docs/README.md) cover the database, the endpoints and why it's built this way.

## Run it yourself

You need Docker, Python 3.11, Node 24 and a GitHub App of your own. The commands are for Windows PowerShell. On macOS or Linux, use `cp` to copy the file and `source venv/bin/activate` to start the venv.

1. [Create a GitHub App](https://github.com/settings/apps/new) with these settings:

   - Callback URL: `http://localhost:8001/github/callback`
   - Setup URL: `http://localhost:8001/github/installed`, with "Redirect on update" on
   - Webhook: off
   - Repository permissions: Administration, read-only. GitHub needs it to show traffic.

   Then create a client secret and keep the page open for step 3.

2. Start Postgres, Redis and Mailpit:

   ```powershell
   docker compose up -d
   ```

3. In `backend/`, install the packages and make your `.env`:

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements-dev.txt
   Copy-Item .env.example .env
   ```

   Fill in `.env` using the [table below](#environment-keys).

4. Create the tables and start the API:

   ```powershell
   alembic upgrade head
   uvicorn app.main:app --reload --port 8001
   ```

5. Start the worker and the scheduler, each in its own terminal in `backend/` with the venv on. Emails and checks don't run without them.

   ```powershell
   celery -A app.celery_app worker --pool=solo --loglevel=info
   celery -A app.celery_app beat --loglevel=info
   ```

   Only Windows needs `--pool=solo`. Restart both after you change backend code, because they don't reload.

6. In `frontend/`, start the website:

   ```powershell
   npm install
   npm run dev
   ```

Open http://localhost:5173 and sign up. The code to confirm your email shows up in Mailpit at http://localhost:8025, so nothing gets sent for real.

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

These go in `backend/.env`:

| Key | What to put |
| --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://tracker:tracker@127.0.0.1:5434/github_tracker` |
| `REDIS_URL` | `redis://127.0.0.1:6380/0` |
| `JWT_SECRET` | Any random text of at least 32 characters |
| `ENCRYPTION_KEY` | A Fernet key, which encrypts the saved GitHub tokens. The command below makes one. |
| `COOKIE_SECURE` | `false` on your computer, `true` on a live site |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | From your GitHub App |
| `GITHUB_APP_SLUG` | The last part of your app's address, `github.com/apps/<name>`. The install button needs it. |
| `API_DOCS` | `true` if you want the API docs at http://localhost:8001/docs |

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

You can leave out the `SMTP_` keys, because email goes to Mailpit by default. `MIGRATION_DATABASE_URL`, `CRON_SECRET`, `RUN_WORKER` and `CLIENT_IP_HEADER` are for a live site. See the [deploy guide](docs/deploy.md) and [render.yaml](render.yaml).

On Windows, use `127.0.0.1` in the database and Redis addresses. With `localhost`, Windows tries IPv6 first and every new connection takes about 2 seconds longer.

### Tests

In `backend/`, run `pytest`, `ruff check .` and `mypy`. In `frontend/`, run `npm run lint`. The backend tests need the Docker services running.

## Contributing

Found a bug? [Open an issue](https://github.com/lorris02/orrery/issues/new). [CONTRIBUTING.md](CONTRIBUTING.md) explains how to send a change. For a security problem, follow [SECURITY.md](SECURITY.md) and don't open an issue.

## Credits

Designed and directed by [Jonathan Ilori](https://github.com/lorris02), with Claude Code as the AI coding agent. The code is under the [MIT license](LICENSE).
