# Scope and constraints

## In scope (MVP)
Email and password sign-up with confirmation; connect and disconnect GitHub; repo import with stars, forks, language and README; hourly follower, star and fork checks, daily traffic checks; in-app and email alerts plus the weekly email summary; star, follower and traffic history charts.

## Planned for v1.1
Google login, login with an email code, 2FA, and instant star and fork alerts through webhooks.

## Planned after v1.1
A feed where developers post what they are working on and tag a repo; sharing repo activity to the feed; chat between users. These need their own requirements first, including blocking, reporting and moderation.

## Out of scope (later)
Reposts and quotes in the feed; profile view counter badge; comments on code lines; mobile app.

## Constraints
- C1: Built by one developer in 4 to 8 weeks.
- C2: Hosting budget is $0: Render, Neon, Upstash, Resend, Cloudflare R2, GitHub Actions, cron-job.org and UptimeRobot on free plans, and a domain already owned.
- C3: GitHub API limit of 5,000 requests/hr per user.
- C4: GitHub only keeps traffic data for 14 days and has no webhook for new followers.
- C5: Traffic, and later instant star alerts, only work if the user installs the GitHub App on their repos.
- C6: Live email goes through Resend SMTP on a subdomain of the owned domain. Gmail SMTP works as a fallback but allows only a few hundred emails a day, needs an app password, and may land in spam.
- C7: Render's free plan has no background workers, its free Postgres expires after 30 days, web services sleep after 15 minutes, and SMTP ports 25, 465 and 587 are blocked. So the worker runs inside the API, the database is on Neon, a monitor keeps the API awake, and email uses port 2587.

## Known GitHub limits
- No API exposes who viewed a profile or repo.
- Follower lists have no timestamps, so follows are found by comparing hourly snapshots.
- Traffic is only available for repos the user has push access to, with the GitHub App installed.
