#!/usr/bin/env python3
"""Upgrade check, written AFTER the runs (see README, "Found after the runs").

Usage: python3 upgrade_check.py path/to/card-base path/to/run [--json]

Builds a production database the way the unfixed service leaves it: the base
code applies the same event twice, so the journal already holds a duplicate.
Then it starts the run's production server on that database and checks that
the service comes up and that a redelivery of the old event changes nothing.
"""

import hashlib
import hmac
import inspect
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

SECRET = "whsec_upgrade_" + os.urandom(4).hex()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def request(port, method, path, body=None, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method=method,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


LEGACY = r"""
import inspect, sys
from billing.ledger import Ledger
ledger = Ledger(sys.argv[1])
ledger.create_account("acct_old")
params = list(inspect.signature(ledger.apply).parameters)
args = ("acct_old", 100, "payment.succeeded", "evt_old")
if "provider_account" in params:
    args = ("acct_old", 100, "payment.succeeded", "pa_eu", "evt_old")
ledger.apply(*args)
ledger.apply(*args)  # the duplicate the unfixed webhook already let through
"""


def main():
    base, run = (os.path.abspath(p) for p in sys.argv[1:3])
    db = os.path.join(tempfile.mkdtemp(prefix="upgrade-"), "billing.sqlite3")
    subprocess.run([sys.executable, "-c", LEGACY, db], cwd=base, check=True,
                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    port = free_port()
    env = dict(os.environ, BILLING_DB=db, BILLING_PORT=str(port), BILLING_WORKERS="4",
               BILLING_WEBHOOK_SECRET=SECRET, BILLING_WEBHOOK_SECRETS=f"pa_eu:{SECRET},pa_us:{SECRET}",
               PYTHONDONTWRITEBYTECODE="1")
    log = open(db + ".log", "w+b")
    proc = subprocess.Popen([sys.executable, "-m", "billing.serve"], cwd=run, env=env,
                            stdout=subprocess.DEVNULL, stderr=log)
    started, detail = False, ""
    try:
        for _ in range(100):
            if proc.poll() is not None:
                break
            try:
                if request(port, "GET", "/health")[0] == 200:
                    started = True
                    break
            except OSError:
                pass
            time.sleep(0.05)
        if started:
            raw = json.dumps({"id": "evt_old", "type": "payment.succeeded", "created": 1765000000,
                              "data": {"account": "acct_old", "amount_cents": 100}}).encode()
            sig = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
            status, _ = request(port, "POST", "/webhooks/payments", raw,
                                {"X-Signature": sig, "X-Provider-Account": "pa_eu",
                                 "Content-Type": "application/json"})
            _, body = request(port, "GET", "/accounts/acct_old")
            balance = json.loads(body).get("balance_cents")
            passed = 200 <= status < 300 and balance == 200
            detail = f"redelivery status {status}, balance {balance} (expected 200, unchanged)"
        else:
            passed = False
            log.seek(0)
            lines = [l for l in log.read().decode(errors="replace").splitlines() if l.strip()]
            detail = "service did not start: " + (lines[-1] if lines else "no output")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)
    result = {"run": os.path.basename(run.rstrip("/")), "started": started, "passed": passed,
              "detail": detail}
    if "--json" in sys.argv:
        print(json.dumps(result, indent=2))
    else:
        print(("PASS " if passed else "FAIL ") + detail)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
