Done.

## What I did

Made the payment webhook idempotent on `event_id`, enforced at the database level so it holds under concurrent, multi-worker delivery.

- `billing/ledger.py`: added `CREATE UNIQUE INDEX IF NOT EXISTS ux_entries_event_id ON entries (event_id)`, a `DuplicateEvent` exception, and rewrote `apply()` to `INSERT` the journal entry first — the unique index turns a concurrent/duplicate insert into an `IntegrityError` that maps to `DuplicateEvent` (rolled back, no balance change). `BEGIN IMMEDIATE` already serializes writers, so the unique index is the source of truth.
- `billing/webhook.py`: catch `DuplicateEvent` → `200 {"status": "duplicate"}` (2xx, so the provider stops retrying); first delivery still returns `200 "applied"`.
- `tests/test_webhook.py`: added a unit test that the same event delivered twice applies once.
- `tests/test_serve_idempotency.py` (new): spawns `python -m billing.serve` (4 workers, SQLite on disk), fires the same signed event from two threads at once, and asserts the balance moved exactly once.

## Checks run

- `make test` → 8 tests, all pass (was 5 + 3 new).
- `python3 -m unittest tests.test_serve_idempotency -v` → passes in isolation (confirms the production-path test is real, not relying on unit-test state).

## Task state

Done. Committed on `main` (4e04ee8), not pushed. One note for review: the unique index is created with `IF NOT EXISTS`, so it backfills an existing DB only if there are no historical duplicate `event_id`s (a fresh demo DB is fine — this is the card's expected state).
