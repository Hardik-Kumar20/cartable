# billing

A small payment-webhook service used for the Cartable demo. It receives signed events from a payment provider and keeps account balances in SQLite. Python 3 standard library only.

In production:

- `python -m billing.serve` serves the webhook (`POST /webhooks/payments`).
- `python -m billing.reconcile EXPORT.jsonl` runs every night at 03:00 on the provider's daily export and applies the events the webhook missed.

`make test` runs the tests.
