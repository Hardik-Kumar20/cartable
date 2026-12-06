import io
import json

from billing.app import make_app
from billing.ledger import Ledger
from billing.webhook import signature_for


def new_app(*accounts):
    ledger = Ledger(":memory:")
    for account in accounts:
        ledger.create_account(account)
    return ledger, make_app(ledger)


def event(event_id, event_type="payment.succeeded", account="acct_1", amount_cents=1000):
    return {
        "id": event_id,
        "type": event_type,
        "created": 1765000000,
        "data": {"account": account, "amount_cents": amount_cents},
    }


def call(app, method, path, body=b"", headers=None):
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": "application/json",
        "wsgi.input": io.BytesIO(body),
    }
    for name, value in (headers or {}).items():
        environ["HTTP_" + name.upper().replace("-", "_")] = value
    captured = {}

    def start_response(status, response_headers):
        captured["status"] = int(status.split()[0])

    payload = b"".join(app(environ, start_response))
    return captured["status"], json.loads(payload)


def deliver(app, evt, signature=None, provider_account="pa_eu"):
    raw = json.dumps(evt).encode()
    if signature is None:
        signature = signature_for(raw, provider_account)
    return call(app, "POST", "/webhooks/payments", raw,
                {"X-Signature": signature, "X-Provider-Account": provider_account})
