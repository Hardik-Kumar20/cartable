"""Parsing payment events, shared by the webhook and the reconciliation job."""

from billing.ledger import UnknownAccount

APPLIED_TYPES = ("payment.succeeded", "payment.refunded")


class MalformedEvent(ValueError):
    pass


def parse(event):
    """Return (event_id, event_type, account, amount_cents) or raise MalformedEvent."""
    try:
        return (event["id"], event["type"], event["data"]["account"],
                int(event["data"]["amount_cents"]))
    except (KeyError, TypeError, ValueError) as err:
        raise MalformedEvent(str(err)) from err


def delta_of(event_type, amount):
    return amount if event_type == "payment.succeeded" else -amount


__all__ = ["APPLIED_TYPES", "MalformedEvent", "UnknownAccount", "delta_of", "parse"]
