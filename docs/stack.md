# Stack

| Part | Choice | Why |
| --- | --- | --- |
| Frontend | React (Vite, JavaScript, ESLint) | Updates only what changed; simpler than Next.js, which also does backend work |
| Backend | FastAPI (Python 3.11) | Automatic validation and API docs, async requests, Python |
| Database | PostgreSQL (17 in development, 18 on Neon; SQLAlchemy 2.0 sync + Alembic) | Safe concurrent writes from the web server and background jobs |
| Background jobs | Celery + Redis (Celery Beat for schedules in development, cron-job.org on the live site) | Jobs survive crashes and retry on failure (NFR4) |
| Email | SMTP, any provider (Mailpit in development) | Open source friendly: anyone running the app uses their own provider |
| Charts | Recharts | Chart components made for React |
| Auth | Argon2 via pwdlib, JWT (PyJWT) in an httpOnly cookie | Argon2 is the current recommended password hash |
