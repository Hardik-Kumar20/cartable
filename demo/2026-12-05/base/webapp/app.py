"""A minimal WSGI application with a login endpoint."""

import json
import secrets
from urllib.parse import parse_qs

USERS = {"alice": "wonderland", "bob": "builder"}


def _send(start_response, status, payload, headers=None):
    body = json.dumps(payload).encode()
    start_response(
        status,
        [("Content-Type", "application/json"), ("Content-Length", str(len(body)))]
        + list(headers or []),
    )
    return [body]


def _form(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    raw = environ["wsgi.input"].read(length) if length else b""
    fields = parse_qs(raw.decode())
    return {key: values[0] for key, values in fields.items()}


def login(environ, start_response):
    form = _form(environ)
    user = form.get("username", "")
    if user in USERS and secrets.compare_digest(USERS[user], form.get("password", "")):
        return _send(start_response, "200 OK", {"token": secrets.token_hex(16)})
    return _send(start_response, "401 Unauthorized", {"error": "invalid credentials"})


def app(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET")
    if path == "/health" and method == "GET":
        return _send(start_response, "200 OK", {"status": "ok"})
    if path == "/login" and method == "POST":
        return login(environ, start_response)
    return _send(start_response, "404 Not Found", {"error": "not found"})
