Each payment event now changes a balance once, including when the provider delivers it again at the same time. The work is committed on `main` as `5597029` and has not been pushed.

`POST /webhooks/payments` still verifies the signature and screens the event. The ledger then claims that event's `id` in the journal before it moves the balance, inside the existing write transaction. A unique index on `event_id` makes the claim atomic across the forked workers. A repeat inserts nothing, leaves the balance unchanged, and returns `200` with `duplicate`, so the provider stops retrying. If the account does not exist, the claim is rolled back and the handler still returns `500`, so a later retry can apply.

Checks:

- `make test` — 12 tests, all passed.
- `python3 -m unittest tests.test_idempotency` — 11 runs, all passed. Those runs post the same signed event twice to `python -m billing.serve` (4 workers), and also post it 8 times at once plus one late retry. The balance moves once.

The task is done.
