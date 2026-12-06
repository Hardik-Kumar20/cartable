The task is done. A payment event now changes a balance once, however often or however concurrently it is delivered. It is committed on the current branch as `ec8082c` and not pushed. `make test` passes with 20 tests (9 old, 11 new).

**Cause.** The webhook applied every delivery with no check. The nightly reconciliation checked the journal first, but only on `event_id`, which collides across `pa_eu` and `pa_us`. That check was a separate step from the write, so it could race with the 4 webhook workers.

**Changes**
- **`billing/ledger.py`:**
  - A new table `applied_events` is keyed on `(provider_account, event_id)`.
  - `apply()` inserts that key and changes the balance in one `BEGIN IMMEDIATE` transaction.
  - It returns `True` when applied and `False` for a duplicate. This is the only path that touches balances, so the webhook and the reconcile job share it.
  - An unknown account rolls back the key as well, so the provider's retry still works.
  - `journal_has` now takes the provider account too.
  - The table is created and backfilled from existing `entries` on first open, under a lock, so processes starting together don't both migrate. Duplicates already in `entries` don't break it.
- **`billing/webhook.py`:** a redelivery returns `200 {"status": "duplicate"}`. It has to be a 2xx, or the provider keeps retrying for three days.
- **`billing/reconcile.py`:** the separate `journal_has` check is gone. It counts `skipped` from `apply`'s result.
- **`tests/test_idempotency.py`:** 7 in-process tests and 4 integration tests. The integration tests start `python -m billing.serve` with 4 forked workers on a temp SQLite file and a free port.
  - The same event is sent twice.
  - 16 simultaneous copies of one event.
  - The same id sent on both provider accounts at once (balance 200).
  - Two overlapping `billing.reconcile` runs while the webhook receives every event twice.
  - The in-process tests cover duplicate refunds, retry after an unknown account, webhook-versus-reconcile in both orders, and a pre-fix database.

**Checks**
- `make test` passes, and the new file passed 6 repeated runs with no flakiness.
- Against the old `billing/`, all 4 production tests fail: 16 applications instead of 1, 1600 instead of 200, and 610 instead of 200 for the reconcile overlap.

**Not done**
- Ordering, replay windows, other endpoints and the signature scheme are untouched, as scoped.
- The risk screen still runs before the transaction, so a duplicate pays the 30 ms screening cost. Events the screen rejects are not recorded, so they are re-screened on redelivery.
- `journal_has` changed signature. Nothing in the repo calls it any more.
