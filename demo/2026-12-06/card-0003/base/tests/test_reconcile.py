import io
import json
import unittest
from unittest import mock

from billing.reconcile import run
from tests.helpers import deliver, event, new_app


def line(evt, provider_account="pa_eu"):
    return json.dumps({"provider_account": provider_account, "event": evt}) + "\n"


@mock.patch("billing.risk.time.sleep", lambda _: None)
class ReconcileTests(unittest.TestCase):
    def test_applies_missed_events_and_skips_journaled_ones(self):
        ledger, app = new_app("acct_1")
        deliver(app, event("evt_1", amount_cents=100))
        export = [line(event("evt_1", amount_cents=100)), line(event("evt_2", amount_cents=50))]
        counts = run(ledger, export, out=io.StringIO())
        self.assertEqual((counts["applied"], counts["skipped"]), (1, 1))
        self.assertEqual(ledger.balance("acct_1"), 150)

    def test_unknown_account_is_left_for_the_next_run(self):
        ledger, _ = new_app()
        counts = run(ledger, [line(event("evt_1", account="acct_x"))], out=io.StringIO())
        self.assertEqual(counts["failed"], 1)


if __name__ == "__main__":
    unittest.main()
