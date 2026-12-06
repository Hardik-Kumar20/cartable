"""Settings, read from the environment."""

import os

WEBHOOK_SECRET = os.environ.get("BILLING_WEBHOOK_SECRET", "whsec_demo_only").encode()
DB_PATH = os.environ.get("BILLING_DB", "billing.sqlite3")
HOST = os.environ.get("BILLING_HOST", "127.0.0.1")
PORT = int(os.environ.get("BILLING_PORT", "8000"))
WORKERS = int(os.environ.get("BILLING_WORKERS", "4"))
