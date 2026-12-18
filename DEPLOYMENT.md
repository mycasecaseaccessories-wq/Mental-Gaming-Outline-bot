# Production deployment (Docker Compose)

The production runtime is the Python Telegram bot under `bot/`. The TypeScript
API and React mockup workspaces are scaffolding and are not required to run it.

## 1. Required configuration

Create a private `.env` from `.env.example` and set `TELEGRAM_BOT_TOKEN`,
`ADMIN_USER_ID`, `ENCRYPTION_KEY`, and `SHARE_BASE_URL` (the public HTTPS URL
used for customer share links). Never commit `.env`, database files, SSH
credentials, Outline API URLs, or certificates.

### Encryption-key migration warning

Older installations derive the Fernet key from `TELEGRAM_BOT_TOKEN` when
`ENCRYPTION_KEY` is absent. Setting a different `ENCRYPTION_KEY` on an existing
database makes previously encrypted server credentials unreadable. Back up the
database and perform a controlled decrypt/re-encrypt migration before changing
keys. For a brand-new installation, set a long random `ENCRYPTION_KEY` before
the first startup and store it securely. Do not rotate it without a migration.

## 2. Prepare the VPS

Use a supported 64-bit Linux distribution, install Docker Engine and the Compose
plugin from Docker's official instructions, and configure a firewall. Expose
only SSH and the required public HTTPS endpoint. Prefer Caddy or Nginx with TLS
in front of the app; do not expose the Waitress port directly to the internet.

```bash
sudo mkdir -p /opt/outline-vpn-bot/data
sudo chown -R 10001:10001 /opt/outline-vpn-bot/data
sudo chmod 700 /opt/outline-vpn-bot/data
```

Clone the repository into `/opt/outline-vpn-bot`, copy `.env.example` to
`.env`, edit it, and restrict permissions:

```bash
cp .env.example .env
chmod 600 .env
```

## 3. Build and start

```bash
docker compose build --pull
docker compose up -d
docker compose ps
docker compose logs --tail=100 -f outline-bot
```

Check health locally on the VPS:

```bash
curl --fail http://127.0.0.1:5000/healthz
```

Expected response: `ok`.

## 4. Backups

The SQLite database is persisted in the host's `./data` directory. For a simple
consistent backup, stop the bot first:

```bash
docker compose stop outline-bot
tar -czf outline-bot-data-$(date -u +%Y%m%dT%H%M%SZ).tar.gz data
docker compose start outline-bot
```

Keep encrypted off-host copies and test restores. A database backup alone is
not sufficient: preserve the matching `ENCRYPTION_KEY` separately.

## 5. Updates and rollback

Back up the database and record the deployed Git commit before updating. Pull
the reviewed release/branch, then run:

```bash
docker compose build --pull
docker compose up -d
docker compose logs --tail=150 outline-bot
```

To roll back, check out the previously deployed commit and rebuild. Do not roll
back across a database migration unless the backup has been restored or the
migration is confirmed backward-compatible.

## 6. Production acceptance checks

- Confirm the configured admin can operate the Telegram bot.
- Confirm Outline server connection and key listing.
- Test key creation, usage, expiry, disable, and deletion.
- Confirm customer share links use the correct HTTPS hostname.
- Confirm expired and disabled keys cannot retrieve access URLs.
- Confirm the database survives container recreation.
- Confirm backups can be restored.

## Customer payments and admin account management

KBZPay, WavePay, AYA Pay, and Manual Payment are managed from the Telegram
Admin Panel under **Payment Accounts**. The Primary Admin can edit account name,
account phone/number, customer instructions, upload or remove a QR-code photo,
and activate/deactivate each method. Methods start inactive and cannot be
activated until an account name and number are saved. Only active methods appear
at customer checkout.

Payment proof is submitted as a Telegram receipt photo or transaction reference.
The admin reviews it manually; VPN key creation occurs only after approval.
This is not automatic provider API/webhook verification. Official merchant API
access and webhook credentials would be needed for automated reconciliation.

Payment account details are stored in the persistent application database, not
in environment variables. Keep the database volume backed up and access restricted.

## Current limitations

This package does not provision a VPS, configure DNS/TLS, or connect to a real
payment provider. Those actions require the owner's VPS/domain access, payment
provider and merchant account credentials, and an approved maintenance window.
The current app has manual payment records; provider-specific payment
verification must be designed after the provider is selected.
