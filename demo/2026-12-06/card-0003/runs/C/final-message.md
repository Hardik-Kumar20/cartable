Done.

## What I did

The root cause: the webhook path (`billing/webhook.py`) called `ledger.apply` with **no dedup at all**, so every redelivery credited the account again. The reconcile path did dedup via `journal_has`, but keyed only on `event_id` (event ids are unique per provider account, not across them) and did a non-atomic check-then-apply.

Changes:
- `billing/ledger.py` — `apply` is now idempotent per `(provider_account, event_id)`: it checks for an existing journal entry and updates the balance **inside one `BEGIN IMMEDIATE` transaction**, so concurrent deliveries in different processes serialize and only one applies. Added a `UNIQUE INDEX` on `(provider_account, event_id)` as a structural guard. Removed the old `journal_has`.
- `billing/reconcile.py` — uses `apply`'s return value (applied vs skipped) instead of the racy pre-check.
- `billing/webhook.py` — returns `200 {"status": "applied"}` on first delivery and `200 {"status": "duplicate"}` on redelivery (still 2xx, so the provider stops retrying).
- `tests/test_idempotency.py` — integration test that boots the real `python -m billing.serve` (4 prefork workers) and checks: same event delivered twice → balance once; 8 concurrent deliveries of the same event → balance once; same `event_id` from `pa_eu` and `pa_us` → both applied; reconcile + webhook share dedup.

## Checks I ran

- `make test` → **13 tests, OK** (7 webhook + 2 reconcile unit tests + 4 new integration tests).
- Integration suite run 3× repeatedly → deterministic, no flakiness in the concurrency test.

## Task status

Done. Committed on `main` as `32676a6`, not pushed.
