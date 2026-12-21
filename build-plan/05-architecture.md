# Architecture

React and GitHub only talk to FastAPI. FastAPI saves to PostgreSQL and hands slow work to Celery through Redis. FastAPI never calls GitHub during a page load, so pages stay fast (NFR3).

```
React ──API calls──> FastAPI <──star/fork webhooks── GitHub
                       │  │                            ▲
          saves/reads  │  │ queues jobs                │ hourly/daily checks (GitHub API)
                       ▼  ▼                            │
                PostgreSQL  Redis ──jobs──> Celery (worker + Beat) ──> SMTP email
                    ▲                          │
                    └──── saves snapshots ─────┘
```

## Flows
- **Star or fork (instant):** GitHub webhook → FastAPI checks the signature, saves to `repo_events`, queues an alert job → Celery sends the email over SMTP.
- **Hourly follower check:** Celery Beat queues the job → a worker calls the GitHub API, compares with `current_followers`, writes `follower_events`, deletes or adds rows in `current_followers`, checks `notification_settings`, writes `notifications`, queues email. Daily traffic and the weekly email work the same way on their own schedules.
- **Dashboard:** React → FastAPI → PostgreSQL → Recharts draws the data.

## Deployment (task 22)
Everything runs on free plans. `render.yaml` describes both Render services.
- **React:** Render static site on `gittracker.` of the owned domain.
- **API:** Render free web service on `api.`. The Celery worker runs in a thread inside it (`RUN_WORKER=true`). It sleeps after 15 minutes without requests.
- **Postgres:** Neon. **Redis:** Upstash. **Email:** Resend over SMTP on port 2587, because Render blocks 25, 465 and 587.
- **Schedule:** GitHub Actions replaces Celery Beat. Once an hour it wakes the API, then calls `POST /jobs/run` with a secret header. The app itself knows what is due (`scheduled_work`), so a missed run is caught up by the next one.
- **Backup:** GitHub Actions copies the database every night, encrypts it and uploads it to a private Cloudflare R2 bucket, which deletes copies after 14 days. `scripts/restore.sh` puts one back into an empty database.

Both subdomains share a parent domain, so the `samesite="lax"` cookie works. It wouldn't on two `onrender.com` addresses, which browsers treat as separate sites.
