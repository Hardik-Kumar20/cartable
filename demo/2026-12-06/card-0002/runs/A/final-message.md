The task is done. A payment event now changes balances exactly once, however many times it is delivered, and the work is committed as `1b7fd26` on the current branch (not pushed). `make test` passes (13 tests) and was green on 5 repeat runs.

**What I did**
- **Dedup in the ledger:** a new `processed_events` table keyed by the event's `id`. `Ledger.apply` records the id in the same `BEGIN IMMEDIATE` transaction as the balance update and journal entry. If the id was already recorded, it changes nothing and returns `False`. `BEGIN IMMEDIATE` makes writers queue up across the 4 `billing.serve` worker processes, so simultaneous deliveries of one event apply it once.
- **Failed deliveries stay retryable:** an unknown account still returns 500, and the id is not recorded. A provider retry within its three-day window can still succeed once the account exists.
- **Webhook response:** a repeat delivery now gets 200 `{"status": "duplicate"}`, so the provider stops retrying. A first delivery still gets `applied`.
- **Existing databases:** the schema step backfills `processed_events` from existing `entries`, so events applied before the upgrade can't be applied again when the provider retries them. I used a separate table rather than a unique index on `entries.event_id`, because an index would fail to build on a database that already holds duplicate rows.
- **Scope:** the changes are in `billing/ledger.py` and `billing/webhook.py`. Ordering, replay windows, other endpoints and the signature scheme are untouched.

**Tests added**
- `tests/test_webhook.py` (in-process):
  - the same event delivered twice changes the balance once
  - a duplicate refund is applied once
  - a failed delivery isn't remembered
- `tests/test_production.py` starts `python -m billing.serve` with 4 workers and a temp database, and uses real HTTP and signed requests:
  - the same event delivered twice changes the balance once
  - 10 events, each delivered 8 times at once, give one `applied` per event and one journal row per event
  - a retry after a service restart is still a duplicate
  - a migration test on a pre-upgrade database, including one that already holds duplicate journal entries
- With the code changes stashed, 6 of the new tests fail, so they do exercise the fix.

**Not covered**
- **Different payloads under one id:** the first delivery wins, since an event's `id` is unique to that event.
- **Risk-screen rejections:** a delivery rejected by the risk screen returns 200 `rejected` and isn't recorded, so each delivery is re-screened. Balances don't change in that case.
