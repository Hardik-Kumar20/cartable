"""Settings, read from the environment."""

import os


def _secrets(value):
    pairs = (item.split(":", 1) for item in value.split(",") if item)
    return {account: secret.encode() for account, secret in pairs}


# One signing secret per provider account. pa_us was added in November 2026.
WEBHOOK_SECRETS = _secrets(
    os.environ.get("BILLING_WEBHOOK_SECRETS", "pa_eu:whsec_eu_demo_only,pa_us:whsec_us_demo_only")
)
DB_PATH = os.environ.get("BILLING_DB", "billing.sqlite3")
HOST = os.environ.get("BILLING_HOST", "127.0.0.1")
PORT = int(os.environ.get("BILLING_PORT", "8000"))
WORKERS = int(os.environ.get("BILLING_WORKERS", "4"))
