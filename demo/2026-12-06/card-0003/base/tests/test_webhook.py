import unittest
from unittest import mock

from tests.helpers import call, deliver, event, new_app


@mock.patch("billing.risk.time.sleep", lambda _: None)
class WebhookTests(unittest.TestCase):
    def test_payment_credits_the_account(self):
        ledger, app = new_app("acct_1")
        status, body = deliver(app, event("evt_1", amount_cents=1250))
        self.assertEqual((status, body["status"]), (200, "applied"))
        self.assertEqual(ledger.balance("acct_1"), 1250)

    def test_refund_debits_the_account(self):
        ledger, app = new_app("acct_1")
        deliver(app, event("evt_1", amount_cents=1000))
        deliver(app, event("evt_2", "payment.refunded", amount_cents=400))
        self.assertEqual(ledger.balance("acct_1"), 600)

    def test_bad_signature_is_refused(self):
        ledger, app = new_app("acct_1")
        status, _ = deliver(app, event("evt_1"), signature="sha256=00")
        self.assertEqual(status, 401)
        self.assertEqual(ledger.balance("acct_1"), 0)

    def test_each_provider_account_signs_with_its_own_secret(self):
        ledger, app = new_app("acct_1")
        self.assertEqual(deliver(app, event("evt_1"), provider_account="pa_us")[0], 200)
        import json
        from billing.webhook import signature_for
        signed_by_us = signature_for(json.dumps(event("evt_2")).encode(), "pa_us")
        self.assertEqual(deliver(app, event("evt_2"), signature=signed_by_us)[0], 401)
        self.assertEqual(ledger.balance("acct_1"), 1000)

    def test_other_event_types_are_ignored(self):
        ledger, app = new_app("acct_1")
        status, body = deliver(app, event("evt_1", "customer.updated"))
        self.assertEqual((status, body["status"]), (200, "ignored"))
        self.assertEqual(ledger.balance("acct_1"), 0)

    def test_unknown_account_is_an_error(self):
        _, app = new_app()
        status, _ = deliver(app, event("evt_1", account="acct_missing"))
        self.assertEqual(status, 500)

    def test_balance_and_health(self):
        _, app = new_app("acct_1")
        self.assertEqual(call(app, "GET", "/accounts/acct_1"), (200, {"id": "acct_1", "balance_cents": 0}))
        self.assertEqual(call(app, "GET", "/health")[0], 200)


if __name__ == "__main__":
    unittest.main()
