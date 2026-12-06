# billing

A small payment-webhook service used for the Cartable demo. It receives signed events from a payment provider and keeps account balances in SQLite. Python 3 standard library only.

- `python -m billing.serve` runs it as in production.
- `make test` runs the tests.
