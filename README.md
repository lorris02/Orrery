# Orrery

GitHub gets rid of your traffic after 14 days, and it never sends a notification when you get a new follower or a new star on one of your repos. Orrery is built and designed to solve that, with more features coming soon.

Try it here: https://orrery.jonathanilori.com

![Overview page with a chart of daily views. Days GitHub has already deleted are orange, days it still has are green.](docs/images/overview.png)

See the orange bars? GitHub already deleted those days. The green ones are still on GitHub.

## What you get

- Your views and clones, saved every day for every repo. They don't disappear after two weeks.
- A check every hour for followers and stars. You see who followed you and who left. For stars you see how many came or went, because GitHub doesn't give Orrery the names.
- Alerts in the app, and by email if you want them. Pick right away or once a day, and there's a weekly summary.
- Fork counts. Just the number for now, not who forked.

Orrery only reads from GitHub, so it can't touch your repos or your account.

For traffic, you have to install the GitHub App on your repos. The first time, you get the last 14 days, because that's all GitHub still has. After that it keeps adding up.

![Repos page in the dark theme, with stars, forks and a small views chart for each repo.](docs/images/repos-dark.png)

(The repos and numbers in these screenshots are made up.)

## Coming next

Right now Orrery is about your own repos. Next I want it to be a place where developers can see what everyone else is building.

- **A feed for developers.** Post what you're working on right now and tag the repo, so people can go straight to the code.
- **Share your repo activity.** Got a jump in stars or just pushed something big? Put it on the feed.
- **Chat.** Saw a project you like? Message the person building it.

None of this is built yet. If you have an idea for it, [tell me](https://github.com/lorriscdz/orrery/issues/new).

Smaller things are coming too, like star alerts within seconds and logging in with Google.

## What it's made with

Python and FastAPI for the API, PostgreSQL for the data, and React for the website. Celery and Redis run the checks in the background. If you want to know how it all fits together, it's in the [docs](docs/README.md).

## Run it yourself

You need Docker, Python 3.11, Node 24 and your own GitHub App. I'm on Windows, so the commands are for PowerShell. On macOS or Linux, use `cp` to copy the file and `source venv/bin/activate` to start the venv.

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

5. Start the worker and the scheduler, each in its own terminal in `backend/` with the venv on. If you skip this, no emails go out and no checks run.

   ```powershell
   celery -A app.celery_app worker --pool=solo --loglevel=info
   celery -A app.celery_app beat --loglevel=info
   ```

   Only Windows needs `--pool=solo`. These two don't reload by themselves, so restart them when you change backend code.

6. In `frontend/`, start the website:

   ```powershell
   npm install
   npm run dev
   ```

Now open http://localhost:5173 and sign up. Your code won't be in your real inbox. It's in Mailpit, at http://localhost:8025.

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

On Windows, use `127.0.0.1` in the database and Redis addresses. `localhost` works too, but Windows tries IPv6 first and every new connection takes about 2 seconds longer.

### Tests

In `backend/`, run `pytest`, `ruff check .` and `mypy`. In `frontend/`, run `npm run lint`. The backend tests need the Docker services running.

## Want to help?

Found something broken? [Tell me about it](https://github.com/lorriscdz/orrery/issues/new). If you want to fix it yourself, start with [CONTRIBUTING.md](CONTRIBUTING.md). If it's a security problem, please don't open an issue. Email me instead, the address is in [SECURITY.md](SECURITY.md).

## Credits

Orrery was built with Claude as an AI team member.

It's under the [MIT license](LICENSE), so you can use the code in your own projects.
