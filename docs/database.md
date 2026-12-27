# Database schema

## Accounts
- `users`: id, email (unique, indexed), password_hash (nullable, empty for Google users), google_id (unique, nullable), email_verified (default false), totp_secret (encrypted, nullable), theme (`light`, `dark`, `system`), accent (`apricot`, `blue`, `violet`, `graphite`), created_at
- `auth_tokens`: id, user_id (FK users, ON DELETE CASCADE), type (`verify`, `login`, `reset`, `email`), token_hash (SHA-256 hex), new_email (nullable, for `email`), expires_at, used_at (nullable), created_at
- `login_sessions`: id_hash (SHA-256 of the id in the cookie), user_id (FK users, ON DELETE CASCADE), expires_at. A row is deleted at logout; all of them when the password or email changes.
- Failed login and verify attempts live in Redis (`login_fail:<email>`, `verify_fail:<email>`) with a 15-minute expiry.

## GitHub data
- `github_accounts`: user_id (unique), github_user_id, username, access_token (encrypted), refresh_token (encrypted, nullable), token_expires_at (nullable), installation_id (empty while the GitHub App isn't installed), traffic_read_at (empty until all traffic was read once, and again after a new install), access_lost_at, followers_read_at, checked_at, and from the GitHub profile name, bio, location, company, website, github_created_at, following, public_repos (all nullable); github_user_id is unique
- `repos`: github_account_id, github_repo_id (unique per account, because a repo can move to another user, who starts fresh), name, description, language, stars, forks, readme_html, pushed_at, synced_at, added_at, traffic_saved_on, is_listed (false when the repo is no longer on the public list; its history stays)

## Tracking
- `repo_events`: repo_id, type (star, unstar, fork), actor_login (nullable, unknown for hourly star and fork checks), amount (default 1), happened_at
- `follower_events`: github_account_id, type (follow, unfollow), actor_login and actor_github_id (empty above 50,000 followers), amount, detected_at
- `current_followers`: github_account_id, follower_login, follower_github_id, first_seen, missing_since
- `follower_counts`: github_account_id, date, count
- `traffic_daily`: repo_id, date, views, unique_views, clones, unique_clones; unique on (repo_id, date)
- `traffic_referrers`: repo_id, date, referrer, count, uniques

## Notifications
- `notifications`: user_id, type, data (JSON), group_key (day, type and repo, so later changes update the same row), read_at, emailed_at (no longer used), created_at
- `notification_settings`: user_id, one on/off column per alert type, in_app_mode (instant or daily), email_enabled, email_mode (instant or daily), summary_from and email_from, refused_address (the address the mail server refused; emails pause while the user still has it) (changes up to here were already reported)

## Jobs and email
- `scheduled_work`: github_account_id, kind (check, traffic, digest, weekly), due_at, failures; one row per account and kind
- `emails`: user_id, kind (code, alert, weekly, notice), to_address (empty for the user's own address), subject, body (encrypted, emptied once sent), covers_from, state (waiting, sent, failed), attempts, next_try_at, created_at, sent_at

## Deleted by itself
Notifications after 90 days, sent and failed emails after 30, used and expired codes after 7, sessions when they expire. Traffic, follower, star and fork history is kept.

## Links
A user has one GitHub account; a GitHub account has many repos, followers and follower events; a repo has many events and traffic rows; a user has many notifications.
