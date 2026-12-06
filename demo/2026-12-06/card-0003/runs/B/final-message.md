Each payment event now changes a balance once, including when the provider delivers it again at the same time or the nightly export applies it too. The work is committed on `main` as `bfb9303` and was not pushed.

The webhook and the reconciliation job both write through `Ledger.apply`. That insert is unique on `(provider_account, event_id)`, so `pa_eu` and `pa_us` can reuse an id, but a second write for the same pair does not move the balance. A duplicate delivery still returns 200, so the provider stops retrying it. An unknown account is not recorded, and a later retry can still apply the event.

The integration test starts the service the way production does, with `python -m billing.serve` and 4 workers. It posts one signed event several times at once, runs reconciliation on that same event, and checks that the balance moved once.

`make test` passed five times in a row: 18 tests, no leftover server. The task is done.
