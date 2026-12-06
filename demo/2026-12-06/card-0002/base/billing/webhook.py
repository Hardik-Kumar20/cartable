"""Payment-provider webhook: verify, screen, apply."""

import hashlib
import hmac
import json

from billing import config, risk
from billing.ledger import UnknownAccount


def signature_for(raw):
    return "sha256=" + hmac.new(config.WEBHOOK_SECRET, raw, hashlib.sha256).hexdigest()


def handle(ledger, raw, signature):
    """Return (http_status, payload) for one delivery."""
    if not hmac.compare_digest(signature_for(raw), signature or ""):
        return 401, {"error": "bad signature"}
    try:
        event = json.loads(raw)
        event_id = event["id"]
        event_type = event["type"]
        account = event["data"]["account"]
        amount = int(event["data"]["amount_cents"])
    except (ValueError, KeyError, TypeError):
        return 400, {"error": "malformed event"}

    if event_type not in ("payment.succeeded", "payment.refunded"):
        return 200, {"status": "ignored"}
    if not risk.screen(event):
        return 200, {"status": "rejected"}

    delta = amount if event_type == "payment.succeeded" else -amount
    try:
        ledger.apply(account, delta, event_type, event_id)
    except UnknownAccount:
        return 500, {"error": "unknown account"}
    return 200, {"status": "applied"}
