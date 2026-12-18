#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
ok() { printf 'OK: %s\n' "$*"; }

[[ -f .env ]] || fail ".env is missing. Copy .env.example to .env and fill every required value."
command -v docker >/dev/null 2>&1 || fail "Docker is not installed."
docker info >/dev/null 2>&1 || fail "Docker daemon is not running or current user lacks permission."
docker compose version >/dev/null 2>&1 || fail "Docker Compose plugin is missing."

mode="$(stat -c '%a' .env 2>/dev/null || stat -f '%Lp' .env)"
[[ "$mode" == "600" ]] || fail ".env permissions must be 600 (run: chmod 600 .env)."

grep -Eq '^TELEGRAM_BOT_TOKEN=[^[:space:]]{20,}$' .env || fail "TELEGRAM_BOT_TOKEN is missing or still a placeholder."
grep -Eq '^ADMIN_USER_ID=[0-9]+$' .env || fail "ADMIN_USER_ID must be a numeric Telegram user ID."
grep -Eq '^ENCRYPTION_KEY=[^[:space:]]{32,}$' .env || fail "ENCRYPTION_KEY must be a stable random secret of at least 32 characters."
grep -Eq '^SHARE_BASE_URL=https://[^[:space:]]+' .env || fail "SHARE_BASE_URL must be the public HTTPS URL."
grep -Eq '^PORT=[0-9]{1,5}$' .env || fail "PORT must be a numeric host port."

port="$(sed -n 's/^PORT=//p' .env | tail -n1)"
(( port >= 1 && port <= 65535 )) || fail "PORT must be between 1 and 65535."

docker compose config -q || fail "docker-compose.yml or .env configuration is invalid."
[[ -d data ]] || warn "data/ does not exist yet; it will be created for the first run."
if [[ -d data ]]; then
  owner="$(stat -c '%u:%g' data 2>/dev/null || true)"
  [[ "$owner" == "10001:10001" ]] || warn "data/ owner is $owner; container UID/GID 10001 may not be able to write. Set owner to 10001:10001."
fi

free_kb="$(df -Pk . | awk 'NR==2 {print $4}')"
(( free_kb >= 2 * 1024 * 1024 )) || warn "Less than 2 GiB free disk space."
mem_kb="$(awk '/MemAvailable:/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)"
(( mem_kb == 0 || mem_kb >= 512 * 1024 )) || warn "Less than 512 MiB available RAM."

ok "Docker Engine and Compose are available."
ok ".env contains the required keys and has mode 600."
ok "Compose configuration validates successfully."
printf '\nPreflight passed. This script did not start, stop, or modify the bot.\n'
