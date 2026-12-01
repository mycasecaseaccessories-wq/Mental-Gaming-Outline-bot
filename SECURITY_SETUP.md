# Phase 1 Security Setup

## Required environment variables

- `TELEGRAM_BOT_TOKEN`: Telegram bot token.
- `ADMIN_USER_ID`: Telegram numeric admin ID.
- `ENCRYPTION_KEY`: required, stable secret used for all new encrypted credentials.
- `LEGACY_ENCRYPTION_KEY`: optional compatibility key for values encrypted by older releases (see migration below).
- `SSH_KNOWN_HOSTS_FILE`: optional path to a trusted OpenSSH known_hosts file.

Generate a new encryption secret on the VPS (do not paste it into chat):

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Store the result in the VPS environment or a permission-restricted `.env` file. Keep it stable and back it up separately from the database. Losing it makes encrypted server credentials unrecoverable.

## Existing database migration

Older versions encrypted server credentials using `ENCRYPTION_KEY` when set, otherwise `TELEGRAM_BOT_TOKEN`. If this installation already has encrypted server records and no dedicated key was previously configured:

1. Set a new random value as `ENCRYPTION_KEY`.
2. Set `LEGACY_ENCRYPTION_KEY` to the exact old `TELEGRAM_BOT_TOKEN` value that was used when those records were encrypted.
3. Restart and verify that saved Outline API credentials and SSH credentials can be read.
4. Keep both keys until a separately tested re-encryption migration has moved all legacy ciphertext to the primary key.

Never change or delete either key until the migration and a database restore test are complete. Do not send either secret to anyone.

## SSH host key verification

The bot now rejects unknown SSH host keys. Add each server's verified host key to the configured known_hosts file before using SSH provisioning. Obtain the fingerprint through the VPS provider's trusted console/documentation and verify it out-of-band; do not blindly trust an unverified `ssh-keyscan` result.

Typical OpenSSH known_hosts entry format:

```
your-vps-ip ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAA...
```

For a non-default SSH port, use `[your-vps-ip]:port` as the host field.

## Phase 1 safeguards

- Customer package purchase is temporarily blocked until payment verification is implemented in Phase 2. This closes the existing free-key issuance path.
- Disabled keys are denied by customer key views and public share pages.
- `start.sh` stops on dependency installation failure instead of hiding it.
