# System design

How Orrery behaves as it grows, where it breaks first, and what to change.

**Status:** approved on 21 December 2026. Section 10 shows what is built before launch and what comes after. The app went live on 24 December 2026. "Today" in this document means before those changes.

**Where the numbers come from**
- **Measured:** the API ran in a container with Render's free size (512 MB, 0.1 CPU), with a database holding 100 made-up users, 14 repos each and one year of history. The databases ran on the same machine, so live requests will be a little slower.
- **Documented:** limits read from each service's own pages on 21 December 2026.
- **Estimated:** marked as estimates. They assume a typical user with 14 repos and under 100 followers, and 0.3 seconds per GitHub request.

## 1. Summary

Before the changes, the app suited **about 30 to 50 users**. With the changes in section 10 marked "before launch", it should reach **about 150 to 250 users**, still for $0.

What breaks first today:

| Order | What | When | What users see |
| --- | --- | --- | --- |
| 1 | Password checks | About 5 logins at the same moment | Login takes 11 seconds. With 12 at once, all of them passed 40 seconds. |
| 2 | Email limit | 100 emails a day. Four busy users can use that up alone. | Alerts vanish, and so do sign-up codes, so nobody new can join |
| 3 | Redis commands | About 30 to 55 connected users | The queue stops: no checks, no emails |
| 4 | Slow jobs block fast ones | From about 60 users | A sign-up code waits behind the nightly traffic jobs |
| 5 | Database hours | When someone has the app open more than about 13 hours a day in total | The whole site goes down until next month |
| 6 | Database size | About 430 users for one year | Nothing new can be saved |

## 2. Users and requests on the free plans

### API (Render free, 0.1 CPU)

| Request | One user | 20 users at once |
| --- | --- | --- |
| Health check | 1 ms | 102 ms, 153 requests a second |
| Notifications | 89 ms | 1.4 s, 12 a second |
| Dashboard | 96 ms | 2.3 s, 7 a second |
| Repo list | 7 ms | 1.5 s, 13 a second |
| Login | 1.6 s | 5 at once: 10.9 s each. 12 at once: over 40 s |

Normal browsing is fine: a page needs about four requests, so two or three people can load a page in the same second. Login is the weak spot. Each password check is slow on purpose and uses 64 MB of memory, and the app allows many at once. Memory rose from 96 MB to 346 MB during the login test.

### Sleep
The API sleeps after 15 minutes without a request. This has two costs:
- The first visitor waits about a minute.
- Background jobs stop too, because the worker lives inside the API. Each hourly wake-up gives it about 15 minutes, which is enough for about 450 follower checks (estimate) but only about 60 users' traffic.

### Other limits

| Service | Free limit | What uses it | Breaks at |
| --- | --- | --- | --- |
| Upstash | 500,000 commands a month | About 7 a minute when idle, and 9 for each job. One user's hourly checks cost 6,600 a month. | About 30 users if awake all month, about 55 if mostly asleep |
| Neon compute | About 400 hours a month | Sleeps after 5 quiet minutes. Open tabs ask for news every minute, which keeps it awake. | A few people with the app open through the day |
| Neon storage | 1 GB | 2.3 MB per user per year. Referrers are 63% of it. | About 430 users for a year |
| Neon traffic | 5 GB a month | The nightly backup reads about half of the database's size, and the app's own reads come on top. | Back up less often once the database is above about 150 MB |
| Render traffic | 5 GB a month | About 230 KB for a first visit | About 20,000 first visits |
| Resend | 100 emails a day | Up to 24 alert emails per user per day | 4 busy users, or 100 weekly emails on a Monday |
| GitHub Actions | 2,000 minutes a month while the repo is private, no limit once it is public | One run an hour and one backup a night | Doesn't grow with users |

## 3. GitHub API

### Limits
- 5,000 requests an hour **per user**, so more users don't compete with each other. The limit is shared with every other app acting for that user, so the app must leave room.
- At most 900 points a minute (one read is one point) and 100 requests at once. The app sends one request at a time, which is what GitHub recommends.
- An app that keeps going after being told to wait can be banned.

### What one user costs

| User | Hourly check | Share of the hourly limit | Time (estimate) |
| --- | --- | --- | --- |
| 14 repos, 100 followers | 3 requests | 0.1% | 1 to 2 s |
| 300 repos, 10,000 followers | 104 | 2% | 30 s, plus 8 s on the first save |
| 100,000 followers | 1,002 | 20% | 5 minutes |
| 450,000 or more | 4,500, then it stops | 90% | Never finishes |

Daily traffic adds 3 requests per repo.

### Problems found
1. **Very large accounts never finish.** The check stops at the safety margin, saves nothing, and starts again an hour later. It uses up the user's limit for nothing.
2. **False unfollows.** The follower list comes in pages. If it changes while it is being read, someone can slip between pages and look as if they left.
3. **Renamed accounts look like an unfollow and a follow**, because followers are stored by name and not by GitHub's permanent id.
4. **Disconnected users are checked forever.** If a user removes access on GitHub, every hourly check fails and retries three times, and the user is never told.
5. **Waiting times are ignored.** A failed request is retried after 10, 20 and 40 seconds even if GitHub asked for longer.

### Proposed rules

| Followers | How often | What is tracked |
| --- | --- | --- |
| Up to 5,000 | Every hour | Names |
| 5,001 to 50,000 | Once a day | Names |
| Over 50,000 | Every hour | Count only, one request |

- Settings tells the user which of these applies to them.
- Before reporting an unfollow, ask GitHub directly whether that person still follows (one request each, at most 20 per check). If more than 20 are missing, wait for the next check to confirm.
- Store GitHub's user id with each follower.
- Obey `retry-after` and `x-ratelimit-reset`.
- Ask with `If-None-Match`. An unchanged page doesn't count against the limit.

### Webhooks or hourly checks

| | Webhooks | Hourly checks |
| --- | --- | --- |
| Speed | Seconds | Up to an hour |
| Names for stars and forks | Yes | No |
| Followers | **Not offered by GitHub** | Yes |
| Needs | The GitHub App installed on the repo, an API that is awake | Only a connected account |
| If the API is down | **Lost.** GitHub waits 10 seconds and doesn't retry. | Caught at the next check |

**Decision: use both.** Webhooks add speed and names. Hourly checks stay as the safety net and correct the totals. To avoid counting a star twice, a webhook saves the event and the repo's new total together, so the next check sees no difference. GitHub's delivery id is stored so a repeated delivery is ignored.

A repo that gets 1,000 stars in an hour sends 1,000 webhooks. That is fine if each one only checks the signature and saves a row, with alerts grouped later.

## 4. Notifications

**Goal:** a user should never want to turn them off.

### Problems today
- Each new follower is a separate notification. 500 new followers in an hour make 500 notifications and one email with 500 lines.
- A busy repo can send an email every hour, up to 24 a day.
- Someone who unfollows and follows again causes two alerts each time.

### Proposed rules

| Rule | How it works |
| --- | --- |
| **Grouping** | One notification per repo, per type, per day. It is updated during the day: "Cinemax got 12 forks today". Followers: up to 3 by name, then "ann, bob and 10 others followed you". |
| **Cancelling out** | Stars are counted as the day's difference. One gained and one lost shows nothing. |
| **Unfollow delay** | An unfollow is held for 24 hours. If the person comes back, nothing is shown. |
| **Refollow** | Following again within 30 days of an unfollow doesn't alert again. |
| **In-app limit** | At most 20 notifications a day. The rest become one line: "and changes in 8 more repos". |
| **Email limit** | One a day by default. Users who choose "as it happens" get at most 4 a day, and the rest go into the next one. |
| **Digest** | The daily email lists every change, largest first, up to 20 lines and a link to the rest. No changes, no email. On the weekly email's day, the two are combined. |
| **Quiet hours** | No alert emails from 22:00 to 08:00 in the user's time zone, which the browser provides. In-app notifications make no sound, so they aren't held. Codes are always sent. |
| **Unsubscribe** | One click from every alert email, without logging in. |
| **Mark all as read** | One button on the Overview, with undo. Built. |

**Changed default:** new users get in-app notifications every hour and one email a day. Today they can get an email every hour.

## 5. Email and the job queue

### Problems today
1. **Emails are lost at the limit.** A failed email is retried for 70 seconds, then dropped. Resend's limit resets at midnight UTC.
2. **Codes and alerts share the limit.** 100 weekly emails on a Monday block every sign-up and password reset that day.
3. **Sign-up can be abused.** Attempts are limited per email address but not per visitor. A script with 100 made-up addresses uses up the day. Resend may also pause sending above 4% bounces.
4. **One line for everything.** The worker does one job at a time, so a code can wait behind minutes of traffic jobs.
5. **One job per user.** This is what uses up the Redis limit.

### Proposed design
- **Outbox table.** Each email is saved in Postgres with its type, state and next try, then sent. Nothing is lost if the queue or Resend is down. Codes are not kept after sending.
- **Daily budget of 100.** 20 are kept for codes, 80 are for everything else. When the 80 are used, alerts wait and join the next day's digest.
- **Retries by cause.** Temporary errors: 1, 5 and 30 minutes, then hourly for a day. Limit reached: after midnight UTC. Bad address: stop, and turn off alerts for it.
- **No duplicates.** Each email carries Resend's idempotency header, which blocks a repeat for 24 hours.
- **Codes go first** in the queue.
- **Batches.** One job checks the users who are due for about 20 seconds, then puts itself at the back of the queue. That replaces a job per user, so Redis use stops growing with users, and a code never waits more than about 20 seconds.
- **Spread the weekly email.** Above 60 users, each user gets a fixed day of the week.
- **Limits per visitor:** 5 sign-ups an hour from one address, and similar limits for login and password reset.

## 6. Frontend, caching and speed

| What | Today | Proposed |
| --- | --- | --- |
| Scripts and styles | Served by Render's global CDN | Tell browsers to keep them for a year. Their names change with every release, so this is safe. |
| `index.html` | Same | Always check for a new version |
| API answers | No caching rules | `private, no-store`. This is personal data, and Render's free API has no edge cache anyway. |
| Moving between pages | Everything is loaded again | Keep answers in memory for 5 minutes |
| Notification refresh | Every minute | Every 15 minutes and when the user returns to the tab. The data only changes hourly. This also lets Neon sleep. |
| Slow first visit | A minute of "Loading…" | Keep the API awake with a free uptime monitor (section 8), and retry quietly for up to 90 seconds before showing a short, general error |
| Password checks | Any number at once, 64 MB each | At most 2 at once, with 19 MB each, the minimum in OWASP's guidance. Old passwords keep working and are updated at the next login. |

## 7. Database

### Indexes
The slowest dashboard query took about 1 ms with 100 users and a year of data, so today's indexes are enough. Two are needed for the proposals above: one that finds a day's notification to update, and one that finds emails waiting to be sent.

### How long data is kept

| Data | Keep | Why |
| --- | --- | --- |
| Daily views and clones | Always | It is the reason to use the app (FR17). 0.4 MB per user per year. |
| Referrers | Daily for 90 days, then one every 14 days | Each row already covers 14 days. Without this they fill the database. |
| Follower counts, star and fork events | Always | The charts need them |
| Notifications | 90 days | Old ones have no use |
| Sent emails | 30 days, without the text | For finding problems |
| Used and expired codes | 7 days | Never needed again |

This would bring storage to under 1 MB per user per year, so 1 GB would last about 1,000 users for a year. Thinning out referrers isn't built yet. Without it, 1 GB lasts about 430 users for a year.

### Backups
- **Today:** Neon's free plan can go back 6 hours. A mistake noticed the next day can't be undone.
- **Built:** a nightly GitHub Actions job makes a copy, encrypts it, and uploads it to a private Cloudflare R2 bucket. A live copy was restored on 24 December 2026. Copies are not stored as GitHub artifacts, because the repo will be public.
- **Kept for 14 days.** The bucket deletes older copies by itself, usually within a day of that.
- **Deleted accounts:** the live database forgets them at once, but they stay in the encrypted copies until those expire, so for about 14 days. The delete form says so. If a copy is ever restored, accounts deleted after it was made must be deleted again.
- The encryption key for GitHub tokens must also be saved in a password manager. Without it, a restored database can't read them and every user has to reconnect.
- **Worst case:** up to 24 hours of data lost. GitHub still has 14 days of traffic, so most of it comes back by itself.

## 8. Monitoring

| Question | Tool | Cost |
| --- | --- | --- |
| Is the site up? | UptimeRobot, every 5 minutes, emails you | Free |
| Did the hourly check really run? | A second UptimeRobot check asks whether the jobs ran in the last 3 hours. This also notices if GitHub switches the schedule off, which it does in public repos after 60 days without activity. | Free |
| What went wrong? | Sentry, 5,000 errors a month. Email addresses, tokens and codes are removed first. | Free |
| How close are we to the limits? | One log line a day: users, emails sent, queue length, database size | Free |

Render keeps logs for 7 days.

**A useful side effect:** checking every 5 minutes keeps the API awake. A month has at most 744 hours and Render allows 750, so one API fits. It removes the slow first visit, lets jobs run at any time, and makes webhooks possible. Two other free APIs already run in the owner's Render workspace, so the tracker gets **its own workspace**. Each workspace has its own 750 hours.

## 9. When something is down

| What is down | Today | Proposed |
| --- | --- | --- |
| **GitHub** | Checks retry 3 times, then wait for the next hour. Saved data still shows. No false unfollows, because everything is read before anything is saved. | Same, plus a "Last updated 3 hours ago" notice on every page |
| **A user's GitHub access** | Fails silently forever | Stop checking, show "Reconnect GitHub", and send one email |
| **Database** | Every page fails | The page retries quietly, then shows a short, general error |
| **Redis** | Login stops, because attempt limits live there. Jobs stop. | Login continues with a stricter limit in memory. Emails wait in the outbox. |
| **Resend** | Emails lost after 70 seconds | They wait in the outbox |
| **API restarts** | Waiting jobs survive | Same |
| **The hourly timer** | Checks are late. A missed weekly email is never sent. | The app remembers what is due, so the next run catches up. cron-job.org starts the checks, with GitHub Actions as a second starter. |

## 10. Changes, in order

### A. Before launch
Without these, the app can fail in its first week.

1. Limit password checks to 2 at once, with less memory each
2. Email outbox, with 20 emails a day kept for codes
3. Sign-up, login and reset limits per visitor
4. Batch jobs, with codes first
5. Notification grouping, daily email by default, email limit, cancelling out, unfollow delay
6. Stop checking users who removed access, and tell them
7. Notification refresh every 15 minutes
8. Rules for large accounts, and obeying GitHub's waiting times
9. Followers stored by GitHub id, and unfollows confirmed
10. Nightly encrypted backup
11. Uptime monitor and the "did it run" check

**Status, 21 December 2026:** 1 to 10 are built. The R2 bucket and the uptime monitor (11) were set up with the deployment on 24 December. Measured again at Render's size:

| What | Before | Now |
| --- | --- | --- |
| 12 logins at once | Over 40 s | 0.8 to 4.2 s |
| Redis commands a month | About 6,600 per user, plus 300,000 | About 220,000 in total (estimate), almost the same with more users |
| Dashboard, 20 users at once | 7 a second | 9 a second |
| Alert emails per user | Up to 24 a day | 1 a day, or up to 4 if chosen |
| Memory when idle | 96 MB | 95 MB |

The first limit to reach is now email: 80 a day for everything except codes, so about 80 users who all have changes on the same day. After that, some alerts arrive a day late, but sign-up keeps working.

### B. Soon after launch

12. Quiet hours and time zones
13. One-click unsubscribe
14. Deleting old data
15. Sentry and the daily usage line
16. Browser caching rules, and answers kept in memory
17. "Last updated" notices, and login that survives a Redis outage
18. Weekly emails spread over the week

### C. When needed

19. Webhooks
20. Paid plans, in this order:

| When | Upgrade | Cost a month |
| --- | --- | --- |
| Over 80 alert emails a day | Resend Pro, 50,000 emails a month | $20 |
| Slow pages at busy times | Render's smallest paid API | $7 |
| Checks can't finish within the hour | A separate worker on Render | $7 |
| Database limits | Neon, pay per use | A few dollars |

The first two should carry the app to about 1,000 users for $27 a month (estimate).

### Not recommended now
- **Several API copies, Kubernetes or Kafka:** nothing measured here needs them.
- **Caching the dashboard in Redis:** the query takes 1 ms, and it would use up Redis commands.
- **Splitting tables by date:** not useful below tens of millions of rows.

## 11. Decisions

1. **Email default:** one email a day.
2. **Large accounts:** count only above 50,000 followers.
3. **Keeping the API awake:** its own Render workspace, with the uptime monitor.
4. **Scope:** all of A before launch, B after it.
5. **Backups:** encrypted, on Cloudflare R2, for 14 days.
6. **The repo will be public.**
