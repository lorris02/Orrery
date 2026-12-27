# Deploy

How the live site is set up, in the order it was done. Everything runs on free plans.

| Part | Service | Address |
| --- | --- | --- |
| Website | Render static site | https://orrery.jonathanilori.com |
| API, with the job worker inside | Render free web service | https://api.orrery.jonathanilori.com |
| Database | Neon, US East | |
| Job queue and limits | Upstash Redis, US East | |
| Email | Resend, from `mail.orrery.jonathanilori.com` | |
| Support email | Cloudflare Email Routing | orrery@jonathanilori.com |
| Hourly start | cron-job.org, with GitHub Actions "Scheduled jobs" as a second starter | |
| Nightly backup | GitHub Actions to Cloudflare R2 | |
| Uptime | UptimeRobot | |

Secrets go only into the service's own settings, Render's environment, or GitHub's secrets. They never go in the repo.

## 1. Render

1. Create a new workspace for Orrery. Each workspace has its own 750 free hours a month, enough to keep one API awake all month.
2. In it, create a Blueprint from this repo. `render.yaml` creates the API and the website.
3. Render generates `JWT_SECRET`, `ENCRYPTION_KEY`, and `CRON_SECRET`. Save `ENCRYPTION_KEY` in a password manager: without it, a restored database can't read any GitHub token.

## 2. Neon

1. Create a project in US East (`aws-us-east-1`), close to Render's Virginia region.
2. Copy the owner's address into Render as `MIGRATION_DATABASE_URL`. Only `alembic upgrade head` uses it, during the build.
3. Deploy once, so the tables exist.
4. In Neon's SQL editor, run `scripts/app_role.sql` with a long random password in place of the placeholder. Use only letters and digits: a character such as `@` breaks the database address. This creates `tracker_app`, which can read and write rows but can't change tables.
5. Put the `tracker_app` address into Render as `DATABASE_URL`, using Neon's pooled host (the one with `-pooler`).

## 3. Upstash

Create a Redis database in US East and put its `rediss://` address into Render as `REDIS_URL`. The app adds `ssl_cert_reqs=required` itself, so the job queue checks the server's certificate.

## 4. GitHub App

Create a GitHub App for the live site:
- Callback URL: `https://api.orrery.jonathanilori.com/github/callback`
- Setup URL: `https://api.orrery.jonathanilori.com/github/installed`, with "Redirect on update" on. Without it, a new install is only noticed at the next hourly check.
- Permissions: the same read-only ones as the development app.

Put its client ID and a new client secret into Render as `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. `GITHUB_APP_SLUG` in `render.yaml` is the name in the app's public address, `github.com/apps/<name>`.

## 5. Resend

1. Add the domain `mail.orrery.jonathanilori.com` in North Virginia and create the DNS records Resend shows. Turn off click and open tracking: the privacy page promises no tracking.
2. Create an API key that can only send, and put it into Render as `SMTP_PASSWORD`.
3. Add a DMARC record: `TXT` on `_dmarc.mail.orrery` with `v=DMARC1; p=none;`.

Resend only sends. Mail to `orrery@jonathanilori.com` is forwarded by Cloudflare: turn on Email Routing for `jonathanilori.com`, let it add its DNS records, and add a rule for the address. The address can't be on `orrery.jonathanilori.com`, because that name is a CNAME to the website. It is shown on the site through `CONTACT_EMAIL` in `frontend/src/site.js`.

## 6. DNS

Point `orrery` and `api.orrery` at the Render services with CNAME records, as Render shows under each service's custom domains. Keep them DNS only, not proxied. Render already runs behind Cloudflare, which sets `CF-Connecting-IP` on every request, and the visitor limits read that header.

**Check after the deploy:** a request with a made-up `CF-Connecting-IP` must still be limited by its real address.

## 7. Hourly start

GitHub skipped every scheduled run in the first hours, so cron-job.org is the main starter. GitHub also turns off schedules in public repos after 60 days without activity, so the "Keep schedules on" workflow switches them on again every Monday.

1. In cron-job.org, create a job for `https://api.orrery.jonathanilori.com/jobs/run`: every hour at minute 17, method `POST`, header `X-Cron-Secret` with Render's generated `CRON_SECRET`. Turn on the email for failed runs. A test run answers 202.
2. Keep minute 17. The update times shown in the app are worked out from it (`HOURLY_MINUTE` in `backend/app/celery_app.py`).
3. As a second starter, in the GitHub repo, set the variable `API_URL` to `https://api.orrery.jonathanilori.com` and the secret `CRON_SECRET` to the same value.
4. Turn the workflow on and run it once:

   ```powershell
   gh workflow enable "Scheduled jobs"
   gh workflow run "Scheduled jobs"
   ```

## 8. Nightly backup

1. In Cloudflare R2, create a private bucket with a rule that deletes objects after 14 days.
2. Create an R2 API token that can only read and write that one bucket.
3. In GitHub, set the secrets `BACKUP_DATABASE_URL` (the Neon owner's address), `BACKUP_PASSPHRASE` (long and random, also saved in a password manager), `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, and `R2_SECRET_ACCESS_KEY`, and the variable `R2_BUCKET`.
4. Turn the workflow on, run it once, and restore that copy locally to prove it works (see [Restore a backup](#restore-a-backup)). The scripts use the `postgres:18` image, which must not be older than Neon's Postgres:

   ```powershell
   gh workflow enable "Nightly backup"
   gh workflow run "Nightly backup"
   ```

## 9. UptimeRobot

- `https://api.orrery.jonathanilori.com/health` every 5 minutes. This also keeps the API awake.
- `https://api.orrery.jonathanilori.com/health/jobs` every hour. It fails when no job ran in the last 3 hours.
- `https://api.orrery.jonathanilori.com/health/backup` every hour. It fails when no backup was saved in the last 2 days.

None of these checks touches the database, so Neon can still sleep between runs.

## Restore a backup

Use Git Bash, not PowerShell. PowerShell's `bash` is a different one, which can't run these scripts.

1. Download the newest `.dump.gpg` file from the R2 bucket.
2. Make an empty database. On Neon, create a new database or branch. To try it locally:

   ```bash
   docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" restore_test'
   ```

3. Restore into it. Use the owner's address, starting with `postgresql://`. The script runs in a container, so your own computer is `host.docker.internal`, not `127.0.0.1`. The first line asks for the passphrase without showing it:

   ```bash
   read -rs BACKUP_PASSPHRASE; export BACKUP_PASSPHRASE
   export RESTORE_DATABASE_URL="postgresql://USER:PASSWORD@host.docker.internal:5434/restore_test"
   bash scripts/restore.sh 2026-12-27T034300Z.dump.gpg
   ```

4. To go live with it, run `scripts/app_role.sql` in that database as the owner. Without it the app gets "permission denied".
5. In Render, set `DATABASE_URL` (the app's user) and `MIGRATION_DATABASE_URL` (the owner) to the new database, and keep the same `ENCRYPTION_KEY`. With a different key, users are asked to reconnect GitHub. Their history stays.
6. Some users have to reconnect GitHub anyway, because GitHub's renewal tokens work once and the copy holds older ones.

## Done when

- On the live site: sign up and get the code by email, connect GitHub, refresh, and see an hourly run.
- A restart on Render brings everything back.
- Both workflows are on, and one run of each passed.
- One backup was restored.
