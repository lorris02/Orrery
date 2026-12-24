#!/usr/bin/env bash
# Restores a backup file into an empty database: scripts/restore.sh <file.dump.gpg>
set -euo pipefail

file="${1:?Name the backup file to restore}"
: "${RESTORE_DATABASE_URL:?is not set}" "${BACKUP_PASSPHRASE:?is not set}"

work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT

tables="$(docker run --rm -e RESTORE_DATABASE_URL postgres:18 sh -c \
  'psql -XAtc "SELECT count(*) FROM pg_tables WHERE schemaname = '"'public'"'" "$RESTORE_DATABASE_URL"')"
if [ "$tables" != "0" ]; then
  echo "That database already has $tables tables. Restore into an empty one." >&2
  exit 1
fi

gpg --batch --quiet --pinentry-mode loopback --decrypt --passphrase-fd 3 \
  --output "$work_dir/copy.dump" "$file" 3<<<"$BACKUP_PASSPHRASE"

docker run --rm -i -e RESTORE_DATABASE_URL postgres:18 sh -c \
  'pg_restore --no-owner --no-privileges --single-transaction --dbname="$RESTORE_DATABASE_URL"' \
  <"$work_dir/copy.dump"

echo "Restored $file"
