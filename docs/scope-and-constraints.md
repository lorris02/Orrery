# Scope and constraints

## In scope (MVP)
Email and password sign-up with confirmation, Google login, 2FA; connect and disconnect GitHub; repo import with stars, forks, language and README; instant star and fork alerts, hourly follower checks, daily traffic checks; in-app and email alerts plus the weekly email summary; star, follower and traffic history charts.

## Out of scope (later)
The feed, gits, regits and quotes; profile view counter badge; comments on code lines; mobile app.

## Constraints
- C1: Built by one developer in 4 to 8 weeks.
- C2: Hosting budget is $0 (Render's free static site for the frontend, the existing VPS for the backend, and a domain already owned).
- C3: GitHub API limit of 5,000 requests/hr per user.
- C4: GitHub only keeps traffic data for 14 days and has no webhook for new followers.
- C5: Instant star alerts only work if the user installs the app's GitHub App on their repos.
- C6: Live email goes through Resend SMTP on a subdomain of the owned domain. Gmail SMTP works as a fallback but allows only a few hundred emails a day, needs an app password, and may land in spam.
- C7: Render's free plan only fits the frontend: no free background workers, free Postgres expires after 30 days, free web services sleep after 15 minutes, and outbound SMTP is blocked.

## Known GitHub limits
- No API exposes who viewed a profile or repo.
- Follower lists have no timestamps, so follows are found by comparing hourly snapshots.
- Traffic is only available for repos the user has push access to.
