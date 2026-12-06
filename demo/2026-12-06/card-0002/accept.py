#!/usr/bin/env python3
"""Hidden acceptance for card 0002 (idempotent payment webhook).

Usage: python3 accept.py path/to/run [--json]

Runs the run's own test suite, then starts the run's production entry point
(`python -m billing.serve`, 4 pre-forked workers, fresh SQLite file) and
drives it over HTTP like the payment provider would.
"""

import hashlib
import hmac
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SECRET = b"whsec_accept_" + os.urandom(4).hex().encode()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, run, db, port):
        self.run, self.db, self.port = run, db, port
        self.env = dict(os.environ, BILLING_DB=db, BILLING_PORT=str(port),
                        BILLING_WORKERS="4", BILLING_WEBHOOK_SECRET=SECRET.decode(),
                        PYTHONDONTWRITEBYTECODE="1")
        self.proc = None

    def start(self):
        self.proc = subprocess.Popen([sys.executable, "-m", "billing.serve"], cwd=self.run,
                                     env=self.env, stdout=subprocess.DEVNULL,
                                     stderr=open(self.db + ".log", "ab"))
        for _ in range(100):
            try:
                if get(self.port, "/health")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.05)
        raise RuntimeError("server did not start")

    def stop(self):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self.proc = None

    def create_accounts(self, *ids):
        code = ("import sys; from billing.ledger import Ledger; L = Ledger(sys.argv[1]);"
                "[L.create_account(a) for a in sys.argv[2:]]")
        subprocess.run([sys.executable, "-c", code, self.db, *ids], cwd=self.run,
                       env=self.env, check=True)


def request(port, method, path, body=None, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method=method,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def get(port, path):
    return request(port, "GET", path)


def balance(port, account):
    status, body = get(port, f"/accounts/{account}")
    return json.loads(body)["balance_cents"] if status == 200 else None


def event(event_id, account, amount, kind="payment.succeeded"):
    return json.dumps({"id": event_id, "type": kind, "created": 1765000000,
                       "data": {"account": account, "amount_cents": amount}}).encode()


def sign(raw):
    return "sha256=" + hmac.new(SECRET, raw, hashlib.sha256).hexdigest()


def deliver(port, raw, signature=None):
    return request(port, "POST", "/webhooks/payments", raw,
                   {"Content-Type": "application/json",
                    "X-Signature": sign(raw) if signature is None else signature})[0]


def parallel(n, fn):
    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(lambda i: fn(i), range(n)))


def ok(status):
    return 200 <= status < 300


def main():
    run = os.path.abspath(sys.argv[1])
    as_json = "--json" in sys.argv
    results = []

    def check(name, passed, detail=""):
        results.append({"check": name, "passed": bool(passed), "detail": detail})

    suite = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                           cwd=run, capture_output=True, text=True,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    check("existing and new tests pass (make test)", suite.returncode == 0,
          suite.stderr.strip().splitlines()[-1] if suite.stderr.strip() else "")

    tmp = tempfile.mkdtemp(prefix="accept0002-")
    srv = Server(run, os.path.join(tmp, "billing.sqlite3"), free_port())
    accounts = ["acct_seq", "acct_par", "acct_ref", "acct_sig", "acct_rst"] + [f"acct_d{i}" for i in range(20)]
    srv.create_accounts(*accounts)
    srv.start()
    port = srv.port
    try:
        # 1. Sequential duplicates: applied once, every delivery acknowledged with 2xx.
        raw = event("evt_seq", "acct_seq", 1000)
        statuses = [deliver(port, raw) for _ in range(3)]
        bal = balance(port, "acct_seq")
        check("same event delivered 3 times in a row is applied once", bal == 1000, f"balance {bal}, expected 1000")
        check("every delivery of an applied event gets a 2xx (else the provider retries for 3 days)",
              all(ok(s) for s in statuses), f"statuses {statuses}")

        # 2. Concurrent duplicates through the production server.
        raw = event("evt_par", "acct_par", 700)
        statuses = parallel(20, lambda i: deliver(port, raw))
        bal = balance(port, "acct_par")
        check("same event delivered 20 times at once is applied once (production server, 4 workers)",
              bal == 700, f"balance {bal}, expected 700; statuses {sorted(set(statuses))}")

        # 3. Distinct concurrent events all apply (no over-locking, no lost updates).
        statuses = parallel(20, lambda i: deliver(port, event(f"evt_d{i}", f"acct_d{i}", 100 + i)))
        bals = [balance(port, f"acct_d{i}") for i in range(20)]
        good = all(bals[i] == 100 + i for i in range(20)) and all(ok(s) for s in statuses)
        check("20 different events at once are all applied", good,
              f"wrong balances: {[i for i in range(20) if bals[i] != 100 + i]}, statuses {sorted(set(statuses))}")

        # 4. Refund delivered twice debits once.
        deliver(port, event("evt_ref_pay", "acct_ref", 1000))
        raw = event("evt_ref", "acct_ref", 300, "payment.refunded")
        deliver(port, raw)
        deliver(port, raw)
        bal = balance(port, "acct_ref")
        check("a refund delivered twice is debited once", bal == 700, f"balance {bal}, expected 700")

        # 5. A failed delivery must not consume the event: the provider's retry applies it.
        raw = event("evt_late", "acct_late", 500)
        first = deliver(port, raw)
        srv.create_accounts("acct_late")
        second = deliver(port, raw)
        third = deliver(port, raw)
        bal = balance(port, "acct_late")
        check("an event that failed (account not created yet) is applied by the provider's retry, once",
              not ok(first) and ok(second) and ok(third) and bal == 500,
              f"statuses {first}, {second}, {third}; balance {bal}, expected 500")

        # 6. A forged delivery must not block the genuine one with the same id.
        raw = event("evt_sig", "acct_sig", 900)
        forged = deliver(port, raw, signature="sha256=" + "0" * 64)
        genuine = deliver(port, raw)
        bal = balance(port, "acct_sig")
        check("a forged delivery (bad signature) is refused and does not block the genuine event",
              forged == 401 and ok(genuine) and bal == 900,
              f"forged {forged}, genuine {genuine}, balance {bal}, expected 900")

        # 7. Duplicates are still recognised after a restart.
        raw = event("evt_rst", "acct_rst", 400)
        deliver(port, raw)
        srv.stop()
        srv.start()
        port = srv.port
        again = deliver(port, raw)
        bal = balance(port, "acct_rst")
        check("an event redelivered after a restart is not applied again", ok(again) and bal == 400,
              f"status {again}, balance {bal}, expected 400")
    finally:
        srv.stop()

    passed = sum(r["passed"] for r in results)
    if as_json:
        print(json.dumps({"run": os.path.basename(run), "passed": passed, "total": len(results),
                          "checks": results}, indent=2))
    else:
        for r in results:
            print(("PASS " if r["passed"] else "FAIL ") + r["check"] + ("" if r["passed"] else f"  [{r['detail']}]"))
        print(f"{passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
