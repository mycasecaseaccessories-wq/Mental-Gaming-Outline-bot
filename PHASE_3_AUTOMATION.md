# Phase 3 — VPN automation safety

## Included in this stage

- Keep expiry enforcement active through the existing APScheduler job.
- In manual-payment mode, an expired key is deleted rather than silently extended.
- A failed Outline API deletion leaves the database record intact so the next scheduler run retries it.
- Add regression tests for both successful expiry deletion and retry-on-failure.

## Payment and renewal policy

The bot currently has no merchant API or verified automatic payment callback. Therefore `auto_renew_days` must not grant extra service time: extending an expired paid subscription without a confirmed payment would provide unpaid service. The field is retained for backward compatibility, but expiry enforcement takes priority. Renewals should be performed only after an admin has verified payment and explicitly issued/extended service.

## Device-limit limitation

The current Outline access-key API does not expose reliable per-device identity or a connected-device count for a shared key. A numeric `device_limit` stored in the bot is therefore not a genuine enforcement mechanism. Do not advertise it as a hard cap.

A real device cap requires a separate device-registration design (one uniquely assigned access key per registered device, with admin/customer device enrollment and revocation), or a VPN protocol/server that exposes per-device identities and session controls. This is not implemented in this stage.

## Verification still required

CI tests cover the scheduler decision path with mocked Outline API calls. They do not prove live VPS scheduling, Telegram delivery, Outline server connectivity, or actual customer traffic termination. Those require staging tests on the configured VPS before production.

## Per-device key registration (added in the current Phase 3 increment)

- Package configuration now includes a device cap (1–10; legacy packages migrate to 1).
- Each approved subscription creates its first device record as Device 1.
- Customers can open Manage Devices, register another device by name, and receive a separate Outline access key for that device.
- Customers can revoke an individual device key without revoking the other devices.
- Device slots are reserved atomically before remote key creation; pending reservations expire after 10 minutes.
- Existing approved purchase orders are migrated by registering their original key as Device 1.
- Device count is enforced by the bot's registry, not by Outline's own per-key device counter.

### Data quota behavior

At present, the package data limit is applied independently to each device key. For example, a 20 GB package with a 3-device cap permits up to 20 GB per registered device, not 20 GB shared across all three devices. A shared aggregate quota requires a separate usage aggregation and enforcement stage and is not implemented yet.

### Operational caveats

- Device registration and revocation are implemented in code and covered by database/CI checks; they have not yet been tested against the live VPS or Outline server.
- Customer device management currently targets the latest approved purchase order for that customer.
- The bot cannot prevent a customer from copying a device's access URL to another physical device; one-key-per-device is an administrative separation and revocation mechanism, not hardware attestation.
