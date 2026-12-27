# API endpoints

The four marked "not built yet" are planned for v1.1.

| Method | Path | Purpose | Req |
| --- | --- | --- | --- |
| GET | /health | Health check | — |
| POST | /auth/signup | Sign up with email and password | FR1 |
| POST | /auth/verify-email | Confirm the email code | FR3 |
| POST | /auth/resend-code | Email a new confirmation code | FR3 |
| POST | /auth/login | Password login, blocked after 5 failures | NFR9 |
| POST | /auth/logout | Log out | FR6 |
| GET | /auth/me | Current user | — |
| POST | /auth/login-code | Email a login code (not built yet) | FR4 |
| POST | /auth/google | Google login (not built yet) | FR2 |
| POST | /auth/2fa/enable | Turn on 2FA (not built yet) | FR5 |
| POST | /auth/password-reset | Email a reset code | FR6 |
| POST | /auth/password-reset/confirm | Set a new password with the code | FR6 |
| GET | /github | Connected GitHub account and its profile, if any | FR7, FR21 |
| GET | /github/connect | Redirect to GitHub OAuth | FR7 |
| GET | /github/callback | GitHub returns the user here | FR7 |
| GET | /github/install | Redirect to the install page of the GitHub App | FR17 |
| GET | /github/installed | GitHub returns the user here after an install, which starts a check | FR17 |
| GET | /github/saved | What is saved for the connected account: repos, days of traffic, changes | FR8 |
| GET | /github/move | The account that can be moved here, right after signing in to GitHub while another user has it | FR7 |
| POST | /github/move | Move that account and its history to this user, and tell the old one by email | FR7 |
| DELETE | /github | Disconnect and delete GitHub data | FR8 |
| POST | /webhooks/github | Receives GitHub webhooks, checks the signature (not built yet) | FR11 |
| GET | /repos | List the user's repos | FR9, FR10 |
| GET | /repos/{id} | One repo with its README | FR10 |
| POST | /repos/import | Refresh: run the hourly check now and read every README | FR9 |
| GET | /repos/import | Whether a refresh is running, and what the last one found | FR27 |
| GET | /repos/{id}/stars/history | Star history chart data | FR15 |
| GET | /followers/history | Follower growth chart data | FR16 |
| GET | /repos/{id}/traffic?from=&to= | Traffic history | FR17 |
| GET | /dashboard/summary | Totals for the dashboard | US1 |
| GET | /dashboard/traffic/{day} | Views and clones of each repo on one day | FR17 |
| GET | /notifications | Notifications, newest first | FR13 |
| POST | /notifications/read-all | Mark everything as read; returns the time used and how many | FR13 |
| POST | /notifications/unread-all | Undo that, with the returned time | FR13 |
| PATCH | /notifications/{id} | Mark as read, or as unread with `read: false` | FR13 |
| GET | /settings/notifications | Alert settings | FR14, FR19 |
| PATCH | /settings/notifications | Change alert settings | FR14, FR19 |
| PATCH | /settings/appearance | Change the theme or accent | FR24 |
| POST | /jobs/run | Start all work that is due, needs the `X-Cron-Secret` header | NFR4 |
| GET | /health/jobs | 503 if no jobs ran in the last 3 hours | — |
| POST | /jobs/backup-saved | The nightly backup says it is done, needs the `X-Cron-Secret` header | NFR4 |
| GET | /health/backup | 503 if no backup was saved in the last 2 days | — |
| POST | /account/email | Email a code to the new address, needs the password | FR20 |
| POST | /account/email/confirm | Change the email with the code | FR20 |
| POST | /account/password | Change the password, needs the current one | FR23 |
| DELETE | /account | Delete the account and all data | NFR8 |
