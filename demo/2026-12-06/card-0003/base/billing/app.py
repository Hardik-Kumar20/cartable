"""WSGI application."""

import json
import re
import sys
import traceback

from billing import webhook
from billing.ledger import UnknownAccount

ACCOUNT_PATH = re.compile(r"^/accounts/([A-Za-z0-9_]+)$")


def _send(start_response, status, payload):
    body = json.dumps(payload).encode()
    reasons = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 404: "Not Found",
               405: "Method Not Allowed", 409: "Conflict", 500: "Internal Server Error"}
    start_response(
        f"{status} {reasons.get(status, 'Status')}",
        [("Content-Type", "application/json"), ("Content-Length", str(len(body)))],
    )
    return [body]


def _body(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    return environ["wsgi.input"].read(length) if length else b""


def make_app(ledger):
    def app(environ, start_response):
        path = environ.get("PATH_INFO", "/")
        method = environ.get("REQUEST_METHOD", "GET")
        try:
            if path == "/health" and method == "GET":
                return _send(start_response, 200, {"status": "ok"})
            if path == "/webhooks/payments" and method == "POST":
                status, payload = webhook.handle(
                    ledger, _body(environ), environ.get("HTTP_X_SIGNATURE"),
                    environ.get("HTTP_X_PROVIDER_ACCOUNT"),
                )
                return _send(start_response, status, payload)
            match = ACCOUNT_PATH.match(path)
            if match and method == "GET":
                try:
                    balance = ledger.balance(match.group(1))
                except UnknownAccount:
                    return _send(start_response, 404, {"error": "unknown account"})
                return _send(start_response, 200, {"id": match.group(1), "balance_cents": balance})
            return _send(start_response, 404, {"error": "not found"})
        except Exception:
            traceback.print_exc(file=sys.stderr)
            return _send(start_response, 500, {"error": "internal error"})

    return app
