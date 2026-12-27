#!/usr/bin/env bash
# Copies the database, encrypts the copy and uploads it to Cloudflare R2.
set -euo pipefail

fail() {
  echo "Backup failed: $1" >&2
  exit 1
}

for name in BACKUP_DATABASE_URL BACKUP_PASSPHRASE R2_ACCOUNT_ID R2_BUCKET AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY; do
  [ -n "${!name:-}" ] || fail "$name is not set"
done

# Names the cause in fixed words, so the address never reaches the logs.
copy_error() {
  case "$(cat "$work_dir/error.txt")" in
    *"server version mismatch"*) echo "the database runs a newer Postgres than this script" ;;
    *"password authentication failed"*) echo "the database refused the user or password" ;;
    *"could not translate host name"*) echo "the server in the database address was not found" ;;
    *"permission denied"*) echo "the database user is not the owner" ;;
    *) echo "the database could not be copied" ;;
  esac
}

case "$BACKUP_DATABASE_URL" in
  *"***"*) fail "the password in BACKUP_DATABASE_URL is hidden behind stars" ;;
  postgresql://*:*@* | postgres://*:*@*) ;;
  *) fail "BACKUP_DATABASE_URL is not a full postgresql:// address" ;;
esac

work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT
file="$(date -u +%Y-%m-%dT%H%M%SZ).dump.gpg"

# Error output is hidden because the logs are public and can name the server.
docker pull -q postgres:18 >/dev/null 2>&1 || true
docker run --rm -e BACKUP_DATABASE_URL postgres:18 \
  sh -c 'pg_dump --format=custom --no-owner --no-privileges "$BACKUP_DATABASE_URL"' \
  2>"$work_dir/error.txt" >"$work_dir/copy.dump" || fail "$(copy_error)"

# Through a file, because a search that ends early would break the pipe and look like a failure.
docker run --rm -i postgres:18 pg_restore --list <"$work_dir/copy.dump" \
  >"$work_dir/tables.txt" 2>/dev/null || fail "the copy can't be read"
for table in users github_accounts repos traffic_daily follower_counts notifications; do
  grep -q "TABLE DATA public $table " "$work_dir/tables.txt" || fail "the copy has no $table table"
done

# An emptied database would otherwise replace the good copies, which are kept for 14 days.
for table in users traffic_daily; do
  docker run --rm -i postgres:18 pg_restore --data-only --table="$table" --file=- \
    <"$work_dir/copy.dump" >"$work_dir/rows.txt" 2>/dev/null || fail "the copy can't be read"
  rows="$(awk '/^COPY /{inside=1; next} /^\\\.$/{inside=0} inside{rows++} END{print rows+0}' "$work_dir/rows.txt")"
  [ "$rows" -gt 0 ] || fail "the $table table is empty"
done

gpg --batch --quiet --pinentry-mode loopback --symmetric --cipher-algo AES256 \
  --passphrase-fd 3 --output "$work_dir/$file" "$work_dir/copy.dump" \
  3<<<"$BACKUP_PASSPHRASE" 2>/dev/null || fail "the copy could not be encrypted"

aws s3 cp --only-show-errors --region auto \
  --endpoint-url "https://$R2_ACCOUNT_ID.r2.cloudflarestorage.com" \
  "$work_dir/$file" "s3://$R2_BUCKET/$file" 2>/dev/null || fail "the copy could not be uploaded"

echo "Saved $file ($(wc -c <"$work_dir/$file") bytes)"
