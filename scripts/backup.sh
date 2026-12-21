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

work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT
file="$(date -u +%Y-%m-%dT%H%M%SZ).dump.gpg"

# Error output is hidden because the logs are public and can name the server.
docker pull -q postgres:17 >/dev/null 2>&1 || true
docker run --rm -e BACKUP_DATABASE_URL postgres:17 \
  sh -c 'pg_dump --format=custom --no-owner --no-privileges "$BACKUP_DATABASE_URL"' \
  2>/dev/null >"$work_dir/copy.dump" || fail "the database could not be copied"

docker run --rm -i postgres:17 pg_restore --list <"$work_dir/copy.dump" 2>/dev/null |
  grep -q "TABLE DATA public users" || fail "the copy has no users table"

gpg --batch --quiet --pinentry-mode loopback --symmetric --cipher-algo AES256 \
  --passphrase-fd 3 --output "$work_dir/$file" "$work_dir/copy.dump" \
  3<<<"$BACKUP_PASSPHRASE" 2>/dev/null || fail "the copy could not be encrypted"

aws s3 cp --only-show-errors --region auto \
  --endpoint-url "https://$R2_ACCOUNT_ID.r2.cloudflarestorage.com" \
  "$work_dir/$file" "s3://$R2_BUCKET/$file" 2>/dev/null || fail "the copy could not be uploaded"

echo "Saved $file ($(wc -c <"$work_dir/$file") bytes)"
