# Production deployment (Docker Compose)

The production runtime is the Python Telegram bot under `bot/`. The TypeScript
API and React mockup workspaces are scaffolding and are not required to run it.

## 1. Required configuration

Create a private `.env` from `.env.example` and set `TELEGRAM_BOT_TOKEN`,
`ADMIN_USER_ID`, `ENCRYPTION_KEY`, and `SHARE_BASE_URL` (the public HTTPS URL
used for customer share links). Never commit `.env`, database files, SSH
credentials, Outline API URLs, or certificates.

### Encryption-key migration warning

New records are encrypted with the required `ENCRYPTION_KEY`. Older databases
may contain values encrypted with the old `TELEGRAM_BOT_TOKEN` fallback or a
previous dedicated key. For an existing database, set `LEGACY_ENCRYPTION_KEY`
to the exact old encryption secret while setting the new `ENCRYPTION_KEY`.
If the old release had no dedicated key, the legacy secret is the exact old
`TELEGRAM_BOT_TOKEN`. Keep both keys until the included migration script has completed successfully
and a restore test has passed. Never guess, rotate, or discard either key.
For a brand-new database, generate a random `ENCRYPTION_KEY` before first startup
and leave `LEGACY_ENCRYPTION_KEY` blank.

For an existing database, back it up first, then stop the bot and run the
migration from the built image. Start the bot again only after it succeeds:

```bash
docker compose stop outline-bot
docker compose run --rm --no-deps outline-bot python /app/scripts/migrate-encryption-key.py
docker compose start outline-bot
```

You may add `--dry-run` to verify that all stored values can be decrypted
before changing the database. Keep the legacy secret until you have verified
the migrated server connections and tested a restore.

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

After the reviewed changes have been approved and merged, clone the approved release into `/opt/outline-vpn-bot`. Do not deploy the draft hardening branch directly to production. Copy `.env.example` to `.env`, edit it, and restrict permissions:

```bash
cp .env.example .env
# Generate a new stable secret only for a brand-new database:
openssl rand -hex 32
# Paste the generated value into ENCRYPTION_KEY in .env, then:
chmod 600 .env
sudo chown -R 10001:10001 data
sudo chmod 700 data

# Validate the VPS, secrets, permissions and Compose configuration first
bash scripts/vps-preflight.sh
```

The app port is bound to `127.0.0.1` only. Put Caddy/Nginx (or another TLS reverse proxy) in front of it and proxy to `127.0.0.1:5000`. Do not open port 5000 in the public firewall. The reverse proxy must preserve the original HTTPS host when generating customer share links.

### SSH host-key trust

SSH provisioning rejects unknown host keys. Before adding a VPS in the Telegram
Admin Panel, obtain its SSH host-key fingerprint from the provider's trusted
console/support and verify it out-of-band. Then add the host key to the persistent
known_hosts file. Example for port 22:

```bash
sudo touch data/known_hosts
sudo chown 10001:10001 data/known_hosts
sudo chmod 600 data/known_hosts
ssh-keyscan -H -p 22 YOUR_VPS_IP >> data/known_hosts
ssh-keygen -lf data/known_hosts -E sha256
```

Compare the displayed fingerprint with the provider-verified fingerprint.
Do not trust ssh-keyscan output by itself. For a custom SSH port, use the same
port in both commands.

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

The SQLite database is persisted in the host's `./data` directory. Run the included helper to stop the bot briefly, archive the data directory, create a SHA-256 checksum, and restart the bot:

```bash
bash scripts/backup.sh
```

Keep encrypted off-host copies and test restores. A database backup alone is
not sufficient: preserve the matching `ENCRYPTION_KEY` separately in a secure
secret store. The backup script deliberately excludes `.env` and secrets.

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
- Confirm backups can be restored and the matching encryption key is available.
- Confirm the public firewall does not expose port 5000; only the TLS reverse proxy is public.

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
