# Manual Payment Setup (MMK + THB)

Phase 2 currently supports a manual receipt-review workflow. Customers select a package, receive the payment instructions for that package currency, send a receipt photo, and wait for an admin to approve or reject it. VPN keys are only created after the admin approval callback succeeds.

## VPS environment variables

Set these variables in the VPS environment or your private service environment file. Do not commit bank/wallet account numbers, credentials, API keys, or payment secrets to GitHub.

- `PAYMENT_MMK_INSTRUCTIONS`: multiline customer-facing transfer instructions for MMK packages.
- `PAYMENT_THB_INSTRUCTIONS`: multiline customer-facing transfer instructions for THB packages.

Example values (replace with your own real merchant/account details on the VPS):

```bash
PAYMENT_MMK_INSTRUCTIONS="KBZPay: <your MMK merchant details>\nWavePay: <your MMK merchant details>"
PAYMENT_THB_INSTRUCTIONS="Thai bank transfer: <your THB account details>"
```

If either variable is empty, the bot tells customers to contact the admin before transferring. Do not ask customers to transfer until correct account details have been configured.

## Customer workflow

1. Customer selects a package.
2. Bot creates one open order per customer/package and displays the matching currency instructions.
3. Customer transfers the exact amount and sends a receipt screenshot as a Telegram photo.
4. Bot forwards the receipt to the primary admin and configured extra admins.
5. Admin checks the actual wallet/bank transaction independently, then presses Approve or Reject.
6. Only an approved order creates an Outline key and records the payment.

The receipt screenshot is evidence for human review; it is not proof of settlement and is never auto-approved. Repeated approval taps are guarded by an atomic order status transition.

## Currency rules

- MMK and THB prices are stored separately per package.
- Payment totals are grouped by currency; do not add MMK and THB together.
- No automatic FX conversion or assumed exchange rate is used.

## Automated provider integration

The current repository does not contain a verified merchant API integration for KBZPay, WavePay, AYA Pay, or a Thai bank/payment gateway. The current workflow therefore uses manual review. A provider adapter and verified callback/webhook signature validation must be added only after the exact merchant product, API documentation, and merchant credentials are available. Never mark an order paid based only on a customer screenshot or an unverified webhook.
