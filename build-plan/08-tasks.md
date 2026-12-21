# Build tasks

Tasks 23 to 28 come from `docs/system-design.md`. Tasks 29 to 32 are the redesign: task 32 replaces the look of task 29 and is split by page, so each page is checked on its own. Tasks 33 to 37 are round 3: polish, brand, security, going public and support. All are done before task 22.

The core loop is built first, so a working app exists by task 16. Tasks 17 to 20 are heavy extras that can move to v1.1. Each task is built, tested and committed in one sitting. Until webhooks (task 17), stars are checked hourly like followers.

| # | Task | Covers | Done when | Status |
| --- | --- | --- | --- | --- |
| 1 | Project setup: repo, backend/ and frontend/, venv, FastAPI and React hello pages, Postgres and Redis running | C1, C2 | `/health` ok, React page loads, Postgres and Redis accept connections | Done |
| 2 | SQLAlchemy models and Alembic, starting with `users` | Schema | `alembic upgrade head` creates `users` | Done |
| 3 | Sign up with email and password, hashed; React sign-up form | FR1, NFR1 | User row exists with an Argon2 hash | Done |
| 4 | Email confirmation over SMTP (Mailpit in development) | FR3 | Code arrives by email; account works only after it's entered | Done |
| 5a | Backend: log in, log out, current user, lockout after 5 failures, resend confirmation code | FR3, FR6, NFR9 | Login works, 6th wrong password refused, a resent code verifies the account | Done |
| 5b | React Router with login, verify and home pages | FR3, FR6 | Sign up, verify, log in and log out all work in the browser | Done |
| 6 | Password reset by email | FR6 | Reset sets a new password that works for login | Done |
| 7 | Connect GitHub with OAuth, token encrypted, minimum scopes | FR7, NFR2, NFR7 | Settings shows GitHub username; token unreadable in DB | Done |
| 8 | Import repos; list and detail with README | FR9, FR10 | Public repos appear with stars, forks, language, README | Done |
| 9 | Disconnect GitHub and delete its data | FR8 | No GitHub rows remain for that user | Done |
| 10 | Celery worker and Beat on Redis, with retries; move signup email to Celery | NFR4 | Test job runs on schedule and retries 3 times on failure | Done |
| 11 | Hourly follower and star checks, under the rate limit | FR11a, FR12, NFR6 | Follow or star from a second account creates an event within the hour | Done |
| 12 | Daily traffic job | FR11a, FR17 | One row per repo per day, no duplicates on re-run | Done |
| 13 | In-app notifications: list, unread count, mark read | FR12, FR13 | New follow shows in the sidebar and can be marked read | Done |
| 14 | Email alerts and alert settings | FR13, FR14, FR19 | Turning a type off stops it; daily mode sends one summary | Done |
| 15 | Weekly summary email | FR18 | Weekly email arrives with followers, stars and traffic | Done |
| 16 | Dashboard summary plus star, follower and traffic charts | FR15–17, US1 | Charts draw from stored data; dashboard under 1 second | Done |
| 17 | GitHub App webhooks for instant star and fork alerts, signature checked | FR11, C5 | Star alert within seconds; fake webhook rejected | To do (v1.1 candidate) |
| 18 | Google login | FR2 | Sign up and log in with Google | To do (v1.1 candidate) |
| 19 | Log in with an email code | FR4 | Code logs in once, before it expires | To do (v1.1 candidate) |
| 20 | Two-factor authentication | FR5 | With 2FA on, login asks for an authenticator code | To do (v1.1 candidate) |
| 21 | Delete account | NFR8 | Every row tied to the user is removed | Done |
| 23 | Login limits: 2 password checks at once with less memory, limits per visitor | Design A1, A3 | 12 logins at once finish or get a clear "busy" answer; a 6th sign-up from one address in an hour is refused | Done |
| 24 | Email outbox with a daily budget | Design A2 | No email is lost when Resend is down; 20 a day are kept for codes | Done |
| 25 | Batch jobs, and a check that they ran | Design A4, A11 | One job does all due work; Redis use doesn't grow with users | Done |
| 26 | Followers by GitHub id, confirmed unfollows, large accounts, lost access | Design A6, A8, A9 | A rename shows nothing; removed access stops checks and tells the user | Done |
| 27 | Grouped notifications and one email a day | Design A5, A7 | 12 forks in a day show as one notification; a quick refollow shows nothing | Done |
| 28 | Nightly encrypted backup to Cloudflare R2 | Design A10 | A copy is restored into an empty database | Done |
| 29 | Redesign of every page, from the approved design plan | NFR5, US1 | Every page works at 360, 768 and 1280 px, by keyboard only, and passes an accessibility scan | Done |
| 30 | GitHub details and avatars: read on connect, refreshed at every check | FR21, FR22 | `/github` returns the profile; notifications carry avatar links | Done |
| 31 | Change email and password | FR20, FR23 | A new email works only after its code; a new password keeps this session and ends the others | Done |
| 32a | Inbox design: menu, avatar menu, overview | NFR5, US1, FR22 | Changes and the 14-day point show on the overview | Done |
| 32b | Inbox design: repos list | FR10 | Every repo with its saved views | Done |
| 32c | Inbox design: repo page with the wall of days | FR10, FR15, FR17 | Green and apricot days match the saved traffic | Done |
| 32d | Profile page | FR21 | Avatar, GitHub details and account dates show | Done |
| 32e | Settings in four tabs | FR8, FR14, FR20, FR23, NFR8 | Email, password, alerts, GitHub and deletion all work | Done |
| 32f | Inbox design: sign-up, login and code pages | FR1, FR3, FR6 | Every page uses the new design | Done |
| 33a | Light, dark and system themes with four accents, saved per user | FR24, NFR10 | The choice follows the user to another browser; no flash on load | Done |
| 33b | Full-height layout, footer, Settings in the menu, 404 page, external links in a new tab | FR26 | Every page fills the window and has the footer | Done |
| 33c | Toasts, skeletons, last and next check, refresh reports what changed | FR27 | Refresh says "2 new stars" or "No changes" | Done |
| 33d | Repos page: language colour, icons, 30-day sparkline, last push, sort, search, filter | FR10 | Each control changes the list; works by keyboard | Done |
| 33e | Charts start at 0, with a message below two days; selecting a day in the overview shows its repos | FR15–17 | One day of data shows the message, not a dot | Done |
| 33f | Landing page, privacy, terms, changelog and status | FR25 | Logged-out visitors see it at `/` without waiting for the API | Done |
| 33g | Every text checked against the writing guides, emails included | — | No text breaks the rules in the guides | Done |
| 38a | All colours, shadows and motion as tokens in `tokens.css`, enforced by stylelint | NFR10 | A hard-coded colour, shadow or duration fails the lint | Done |
| 38b | First fixes from `docs/ui-review.md`: account menu, toast place, autofill, day wall, wall contrast, page widths, README headings | FR10, FR15–17 | Each fix is seen in both themes at 390 px and desktop | Done |
| 38c | Second list: repo rows, chart labels and range, profile, 404, landing, sign-up terms, and the small polish items | FR10, FR25 | Same as 38b | Done |
| 38h | Profile stats: following, public repos and joined date saved on the profile sync (one migration); shown with followers on the profile page. After 38c | FR10 | The profile shows all four after the next check | Done |
| 38d | Surface layers and the sticky header | NFR10 | Page, sidebar, cards and popovers differ in both themes | Done |
| 38e | One popover module, theme button, tooltips and the new footer | NFR10 | Every popover works by keyboard and closes with Escape | Done |
| 38f | Motion and feedback | — | Nothing moves with reduced motion on; nothing but charts and waiting takes over 250 ms | Done |
| 38g | Command palette, shortcuts, show password, README copy button, chart tooltip | — | Each works by keyboard and passes the accessibility scan | Done |
| 34 | Brand: new name, SVG logo, favicon set, apple touch icon, Open Graph image | — | The icon is readable at 16 px in both themes; a shared link shows the image | Waiting: name |
| 35a | Security headers, hidden API docs, origin check, general request limit | NFR13 | Every answer has the headers; another site can't log a user out | Done |
| 35b | Passwords of 12 characters, checked against known breaches | NFR11 | A leaked password is refused; only 5 characters of its hash leave the server | Done |
| 35c | Sessions on the server | NFR12 | A copied cookie stops working after logout | Done |
| 35d | No values in database errors; old rows deleted | NFR2 | Rows older than the limits are gone after the next hourly run | Done |
| 35e | Tests, lint and security scans on every push; Dependabot | — | A failing check shows on GitHub | Done |
| 35f | At deploy: a limited database user for the app and an R2 key for one bucket | — | The app's user can't change tables | To do, with 22 |
| 36b | README with screenshots and setup steps, `.env.example`, LICENSE (MIT), SECURITY.md, CONTRIBUTING.md | — | A new developer can start the app from the README alone | To do |
| 36c | Keepalive, so GitHub doesn't stop the schedules after 60 days | FR11a | The schedules stay on without a commit | To do |
| 36d | Sentry for errors, without personal data; Cloudflare Web Analytics, without cookies | — | A test error arrives with no email, token or code in it | Waiting: accounts |
| 36e | Meta tags, `robots.txt`, sitemap | FR25 | Only public pages can be indexed | To do |
| 36f | Repo goes public, with branch protection on main; source links and Contact switched on | — | gitleaks is clean on the full history first | Waiting: owner |
| 37 | Support, hidden until the repo and the Sponsors profile are live: FUNDING.yml, star button with count, Support links, one note after 7 days, share button | — | The note never returns once closed | To do |
| 22 | Deploy on free hosting: Render (static site and API with the job worker inside), Neon, Upstash, Resend, GitHub Actions for the schedule. Turn the "Scheduled jobs" and "Nightly backup" workflows back on: `gh workflow enable "Scheduled jobs"` and `gh workflow enable "Nightly backup"` | C2, NFR3 | Live site works end to end; restart brings every process back; both workflows are on and one run of each passes | To do |
