"""Nightly reconciliation: `python -m billing.reconcile EXPORT.jsonl`.

The provider's daily export lists every event of the day, one JSON object per
line: {"provider_account": "pa_eu", "event": {...}}. Events the webhook missed
(an outage, a deploy) are applied here; events already in the journal are
skipped. Run by cron at 03:00, while the webhook keeps serving.
"""

import json
import sys

from billing import config
from billing.events import APPLIED_TYPES, MalformedEvent, delta_of, parse
from billing.ledger import Ledger, UnknownAccount


def run(ledger, lines, out=sys.stdout):
    counts = {"applied": 0, "skipped": 0, "ignored": 0, "failed": 0}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            provider_account = record["provider_account"]
            event_id, event_type, account, amount = parse(record["event"])
        except (ValueError, KeyError, TypeError, MalformedEvent):
            print(f"line {number}: malformed, skipped", file=out)
            counts["failed"] += 1
            continue
        if event_type not in APPLIED_TYPES:
            counts["ignored"] += 1
            continue
        if ledger.journal_has(event_id):
            counts["skipped"] += 1
            continue
        try:
            ledger.apply(account, delta_of(event_type, amount), event_type, provider_account, event_id)
        except UnknownAccount:
            print(f"line {number}: unknown account {account}, left for tomorrow", file=out)
            counts["failed"] += 1
            continue
        counts["applied"] += 1
    return counts


def main(argv):
    if len(argv) != 2:
        print("usage: python -m billing.reconcile EXPORT.jsonl", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as export:
        counts = run(Ledger(config.DB_PATH), export)
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
