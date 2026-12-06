"""Payment-provider webhook: verify, screen, apply."""

import hashlib
import hmac
import json

from billing import config, risk
from billing.events import APPLIED_TYPES, MalformedEvent, delta_of, parse
from billing.ledger import UnknownAccount


def signature_for(raw, provider_account):
    secret = config.WEBHOOK_SECRETS[provider_account]
    return "sha256=" + hmac.new(secret, raw, hashlib.sha256).hexdigest()


def handle(ledger, raw, signature, provider_account):
    """Return (http_status, payload) for one delivery."""
    if provider_account not in config.WEBHOOK_SECRETS:
        return 401, {"error": "unknown provider account"}
    if not hmac.compare_digest(signature_for(raw, provider_account), signature or ""):
        return 401, {"error": "bad signature"}
    try:
        event = json.loads(raw)
        event_id, event_type, account, amount = parse(event)
    except (ValueError, MalformedEvent):
        return 400, {"error": "malformed event"}

    if event_type not in APPLIED_TYPES:
        return 200, {"status": "ignored"}
    if not risk.screen(event):
        return 200, {"status": "rejected"}

    try:
        ledger.apply(account, delta_of(event_type, amount), event_type, provider_account, event_id)
    except UnknownAccount:
        return 500, {"error": "unknown account"}
    return 200, {"status": "applied"}
