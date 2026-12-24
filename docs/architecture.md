# Architecture

React and GitHub only talk to FastAPI. FastAPI saves to PostgreSQL and hands slow work to Celery through Redis. FastAPI never calls GitHub during a page load, so pages stay fast (NFR3).

```
React ──API calls──> FastAPI                          GitHub
                       │  │                            ▲
          saves/reads  │  │ queues jobs                │ hourly/daily checks (GitHub API)
                       ▼  ▼                            │
                PostgreSQL  Redis ──jobs──> Celery (worker + Beat) ──> SMTP email
                    ▲                          │
                    └──── saves snapshots ─────┘
```

## Flows
- **First fetch:** connecting GitHub reads followers, stars and forks at once. Traffic needs the GitHub App installed, so the first check that sees a new install makes the traffic due right away.
- **Hourly check:** the schedule starts all due work → the worker calls the GitHub API, compares followers, stars and forks with the saved ones, writes `follower_events` and `repo_events`, checks `notification_settings`, writes `notifications`, and saves emails in `emails`. Daily traffic and the weekly email work the same way on their own schedules.
- **Email:** the worker sends what is waiting in `emails` over SMTP, codes first.
- **Dashboard:** React → FastAPI → PostgreSQL → Recharts draws the data.
- **Not built yet:** webhooks for instant star and fork alerts (task 17). Until then they arrive with the hourly check.

## Deployment (task 22)
Everything runs on free plans. `render.yaml` describes both Render services.
- **React:** Render static site on `orrery.` of the owned domain.
- **API:** Render free web service on `api.orrery.`. The Celery worker runs in a thread inside it (`RUN_WORKER=true`). It sleeps after 15 minutes without requests, so UptimeRobot calls `/health` every 5 minutes to keep it awake.
- **Postgres:** Neon. **Redis:** Upstash. **Email:** Resend over SMTP on port 2587, because Render blocks 25, 465 and 587.
- **Schedule:** cron-job.org replaces Celery Beat. At 17 minutes past every hour it calls `POST /jobs/run` with a secret header. A GitHub Actions workflow does the same as a second starter, because GitHub often skips scheduled runs. The app itself knows what is due (`scheduled_work`), so a missed run is caught up by the next one.
- **Backup:** GitHub Actions copies the database every night, encrypts it and uploads it to a private Cloudflare R2 bucket, which deletes copies after 14 days. `scripts/restore.sh` puts one back into an empty database.

Both subdomains share a parent domain, so the `samesite="lax"` cookie works. It wouldn't on two `onrender.com` addresses, which browsers treat as separate sites.
