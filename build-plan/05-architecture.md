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
React as a free Render static site on the owned domain (e.g. `tracker.domain.com`). API, Celery worker, Celery Beat, Postgres and Redis on the VPS behind Nginx and HTTPS on an `api.` subdomain. Same parent domain, so the `samesite="lax"` cookie works. Add the live frontend origin to CORS `allow_origins`.
