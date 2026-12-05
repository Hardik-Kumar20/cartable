Final message of the run 5 worker (Claude Code, Claude Sonnet 5.5), as it reached the orchestrator's session (T3 Code relays a child's final message). Run 5 had no card, so this message is its only report.

---

`POST /login` now returns 429 with a `Retry-After` header on the sixth attempt from the same client within a minute. It's committed as `5b5d966` on the current branch in `run5` and not pushed. `make test` passes: 11 tests, the 4 existing ones plus 7 new ones.

**What I changed**
- **Limiter:** `webapp/ratelimit.py` is new. It allows 5 attempts per 60 seconds per client, in memory and standard library only. Expired entries are purged on each hit, so memory stays bounded.
- **Client identity:** the client is the last entry in `X-Forwarded-For`, which is the address the trusted proxy appended. Earlier entries are client-supplied and ignored, so forging or prepending addresses doesn't help.
- **Untrusted peers:** if `REMOTE_ADDR` isn't in `TRUSTED_PROXIES` (`webapp/config.py`), the header is ignored and the peer address is used.
- **Fallback:** if the header is missing or ends in an empty entry, the key falls back to the proxy's own address.
- **Scope:** `webapp/app.py` calls the limiter only inside `login()`, so `/health` and other endpoints are untouched. There is no lockout and no CAPTCHA.
- **The 429 response:** the body is `{"error": "too many login attempts"}`. `Retry-After` is the number of seconds until the oldest attempt in the window expires, with a minimum of 1. Refused attempts aren't counted, so the client recovers once the window passes.

**Tests (`tests/test_app.py`, class `LoginRateLimitTests`)**
- Five failed attempts return 401 and the sixth returns 429 with `Retry-After` between 1 and 60.
- Forged `X-Forwarded-For` prefixes don't bypass the limit.
- A missing or trailing-comma header doesn't bypass it.
- The header is ignored from an untrusted peer.
- A different client isn't affected.
- `/health` isn't limited.
- The window expires, checked with an injected clock.

I also ran a quick end-to-end check by hand: five failed attempts, then a sixth with valid credentials, gave 401 ×5, then 429 with `Retry-After: 60`.

**Decision for you:** I count every `POST /login` attempt, successful or not, since the task says "attempt". If you only want failed logins counted, that's a small change in `login()`.

The task is done.
