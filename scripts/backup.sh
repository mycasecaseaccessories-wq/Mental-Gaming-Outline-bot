#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

command -v docker >/dev/null 2>&1 || { echo "Docker is required." >&2; exit 1; }
[[ -f .env ]] || { echo ".env is missing." >&2; exit 1; }
[[ -d data ]] || { echo "data/ directory is missing; nothing to back up." >&2; exit 1; }
[[ -f data/bot.db ]] || { echo "data/bot.db is missing; refusing to create an empty backup." >&2; exit 1; }

BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ARCHIVE="$BACKUP_DIR/outline-bot-data-$STAMP.tar.gz"
MANIFEST="$(mktemp)"
WAS_RUNNING=0
if docker compose ps --status running -q outline-bot 2>/dev/null | grep -q .; then
  WAS_RUNNING=1
fi

cleanup() {
  rm -f "$MANIFEST"
  if (( WAS_RUNNING )); then
    docker compose start outline-bot >/dev/null || echo "WARNING: could not restart outline-bot automatically." >&2
  fi
}
trap cleanup EXIT

if (( WAS_RUNNING )); then
  echo "Stopping bot briefly for a consistent SQLite backup..."
  docker compose stop outline-bot
fi

{
  printf 'created_utc=%s\n' "$STAMP"
  printf 'git_commit=%s\n' "$(git rev-parse HEAD 2>/dev/null || echo unknown)"
  printf 'database=data/bot.db\n'
  printf 'encryption_key_included=no\n'
} > "$MANIFEST"

tar -czf "$ARCHIVE" -C "$ROOT_DIR" data -C "$(dirname "$MANIFEST")" "$(basename "$MANIFEST")"
sha256sum "$ARCHIVE" > "$ARCHIVE.sha256"
tar -tzf "$ARCHIVE" >/dev/null
echo "Backup created: $ARCHIVE"
echo "Checksum: $ARCHIVE.sha256"
echo "IMPORTANT: .env and ENCRYPTION_KEY are not included. Store the matching secret separately in a secure password manager/off-host secret store."
