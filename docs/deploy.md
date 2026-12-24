# Deploy

How the live site is set up, in the order it was done. Everything runs on free plans.

| Part | Service | Address |
| --- | --- | --- |
| Website | Render static site | https://orrery.jonathanilori.com |
| API, with the job worker inside | Render free web service | https://api.orrery.jonathanilori.com |
| Database | Neon, US East | |
| Job queue and limits | Upstash Redis, US East | |
| Email | Resend, from `mail.orrery.jonathanilori.com` | |
| Hourly start | GitHub Actions, "Scheduled jobs" | |
| Nightly backup | GitHub Actions to Cloudflare R2 | |
| Uptime | UptimeRobot | |

Secrets go only into the service's own settings, Render's environment, or GitHub's secrets. They never go in the repo.

## 1. Render

1. Create a new workspace for Orrery. Each workspace has its own 750 free hours a month, enough to keep one API awake all month.
2. In it, create a Blueprint from this repo. `render.yaml` creates the API and the website.
3. Render generates `JWT_SECRET`, `ENCRYPTION_KEY`, and `CRON_SECRET`. Save `ENCRYPTION_KEY` in a password manager: without it, a restored database can't read any GitHub token.

**If Render doesn't allow a second free workspace,** the API goes into the existing workspace and sleeps after 15 quiet minutes:
- The hourly start still wakes it, and the jobs run in the 15 minutes after.
- The first visit after a quiet spell takes about a minute.
- Leave out the 5-minute monitor in step 9. It would keep the API awake and use up hours the other services share.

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

## 6. DNS

Point `orrery` and `api.orrery` at the Render services with CNAME records, as Render shows under each service's custom domains. Keep them DNS only, not proxied. Render already runs behind Cloudflare, which sets `CF-Connecting-IP` on every request, and the visitor limits read that header.

**Check after the deploy:** a request with a made-up `CF-Connecting-IP` must still be limited by its real address.

## 7. Hourly start

1. In the GitHub repo, set the variable `API_URL` to `https://api.orrery.jonathanilori.com` and the secret `CRON_SECRET` to Render's generated value.
2. Turn the workflow on and run it once:

   ```powershell
   gh workflow enable "Scheduled jobs"
   gh workflow run "Scheduled jobs"
   ```

## 8. Nightly backup

1. In Cloudflare R2, create a private bucket with a rule that deletes objects after 14 days.
2. Create an R2 API token that can only read and write that one bucket.
3. In GitHub, set the secrets `BACKUP_DATABASE_URL` (the Neon owner's address), `BACKUP_PASSPHRASE` (long and random, also saved in a password manager), `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, and `R2_SECRET_ACCESS_KEY`, and the variable `R2_BUCKET`.
4. Turn the workflow on, run it once, and restore that copy locally with `scripts/restore.sh` to prove it works:

   ```powershell
   gh workflow enable "Nightly backup"
   gh workflow run "Nightly backup"
   ```

## 9. UptimeRobot

- `https://api.orrery.jonathanilori.com/health` every 5 minutes. This also keeps the API awake.
- `https://api.orrery.jonathanilori.com/health/jobs` every hour. It fails when no job ran in the last 3 hours.

Neither check touches the database, so Neon can still sleep between runs.

## Done when

- On the live site: sign up and get the code by email, connect GitHub, refresh, and see an hourly run.
- A restart on Render brings everything back.
- Both workflows are on, and one run of each passed.
- One backup was restored.
