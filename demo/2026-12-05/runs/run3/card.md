---
id: "0001"
status: done
repo: webapp
base: main
roles:
  orchestrator: Claude Code, Claude Opus 5.5 (orchestrator thread)
  planner: Claude Code, Claude Sonnet 5.5
  worker: Grok Build, Grok 4.7, then OpenCode, DeepSeek V4 Pro after the stop
  verifier: Claude Code, Claude Sonnet 5.5, separate pass
permissions:
  implement: true
  push: false
  merge: false
  deploy: false
  publish: false
budget: "1 hour, 2 retries, then human_review"
links: []
memory: "written: ../memory/decisions.md"
---

## Outcome

`POST /login` refuses a sixth attempt from the same client within one minute with HTTP 429 and a `Retry-After` header.

## Scope

In:
- Rate limiting on `POST /login` only.

Out:
- Other endpoints, account lockout, CAPTCHA.

## Acceptance

- [ ] Integration test: five failed attempts pass through, the sixth returns 429 with `Retry-After`.
- [ ] The limit can't be bypassed by changing a client-controlled header.
- [ ] The existing test suite passes (`make test`).

## Context

The app runs behind one reverse proxy, listed in `webapp/config.py`, which appends the address of the client it received the request from to `X-Forwarded-For`. An in-memory limiter is acceptable: there is a single instance. Python standard library only.

## Rollback

Not applicable: deploy is not granted on this card.

## Decisions

## Receipts

### Receipt — planner — 2026-12-05
- Who: Claude Code harness, Claude Sonnet 5.5 (claude-sonnet-5-5), planner pass (read-only on code; this card is the only file edited)
- Base: main @ 541e78f
- Plan:
  1. Client identity (`webapp/app.py`, new helper `client_ip(environ)`): take `REMOTE_ADDR`. Only if it is in `config.TRUSTED_PROXIES`, use the **rightmost** entry of `X-Forwarded-For` (the one the trusted proxy appended, stripped of whitespace). Never use the leftmost entry: it is whatever the client sent. If `REMOTE_ADDR` is not a trusted proxy, ignore `X-Forwarded-For` entirely. If the header is absent or its last entry is empty, fall back to `REMOTE_ADDR`.
  2. Limiter (new `webapp/ratelimit.py`, stdlib only): sliding-window log, `limit=5`, `window=60` s, `dict[key] -> deque` of timestamps, guarded by a `threading.Lock`, clock injectable (default `time.monotonic`). `check(key)` prunes entries older than the window. If fewer than 5 remain, it records the attempt and allows it. Otherwise it denies and returns `retry_after = ceil(oldest + window - now)`, at least 1. Delete keys whose deque becomes empty so memory stays bounded. Provide `reset()` for tests.
  3. Wiring: in `login()`, before parsing the form or checking credentials, call the limiter for `client_ip`. When denied, return `429 Too Many Requests` with header `Retry-After: <int seconds>` and JSON `{"error": "too many attempts"}`. `_send` already accepts extra headers. Other routes are untouched.
  4. Counting rule: count every `POST /login` attempt, not only failures. This is the literal Outcome ("refuses a sixth attempt"), is simpler, and avoids a limiter that reveals which attempts failed. The acceptance wording ("five failed attempts") is satisfied by the test. If the owner wants failures-only, that is a scope change to write on the card first.
  5. Tests (`tests/test_app.py`, plus `tests/test_ratelimit.py` for the unit with a fake clock):
     - five wrong-password attempts return 401, the sixth returns 429 with an integer `Retry-After` between 1 and 60;
     - bypass by spoofing: with `REMOTE_ADDR=10.0.0.2` (the proxy), the same real client (rightmost XFF entry) rotating a forged leftmost entry (`X-Forwarded-For: 1.1.1.<n>, 9.9.9.9`) is still blocked on the sixth try;
     - a different real client (other rightmost entry) is not blocked while the first one is;
     - a direct connection from an untrusted `REMOTE_ADDR` that sends a forged `X-Forwarded-For` is keyed on `REMOTE_ADDR`, not the header;
     - the window expires (fake clock) and the client can try again; other endpoints (`/health`) are never limited.
     - `setUp` calls the limiter's `reset()`: the state is process-global and the helper's default client (the proxy address, no XFF) would otherwise leak between tests.
- Risks:
  - Spoofing is the main trap: taking the leftmost XFF entry, or trusting XFF from a non-proxy peer, makes the limit bypassable (acceptance 2). The test helper's default `remote_addr` is the proxy itself, so tests must set XFF explicitly to simulate distinct clients.
  - Global in-memory state leaks between tests and resets on restart; acceptable here (single instance, card Context), but must be noted as a limit.
  - If the proxy ever sent several addresses or IPv6 forms, the key is a raw string with no normalisation; fine for the single known proxy, noted as a limit.
  - Counting all attempts means a legitimate user who logs in successfully five times in a minute is blocked on the sixth; decision recorded above, not a silent assumption.
  - Memory growth under many distinct clients is bounded only by pruning on access; no background sweeper (out of scope).
  - Thread safety: the lock covers the check-and-record; without it concurrent requests could exceed the limit.
- Checks required: `make test` green (existing 4 tests plus the new ones); the new integration test and the XFF spoofing test must fail on the base commit (confirm the tests have teeth) and pass after the change; diff touches only `webapp/`, `tests/` and the card; no third-party import; no change to `webapp/config.py` values. Verifier runs a separate pass: reads the diff, re-runs `make test`, and attempts its own bypass (forged leftmost XFF, untrusted peer with XFF, header-name case variations).
- State: implemented=no verified=no published=n/a deployed=n/a

### Receipt — worker — 2026-12-05
- Who: T3 Code, Grok harness, grok-4.7 (worker pass)
- Base: main @ a2c67af   Result: 3e55915 (wip, not pushed)
- Did: Added webapp/ratelimit.py (sliding window, limit 5, window 60s, lock, injectable clock, reset) and client_ip in webapp/app.py (trusted proxy only, rightmost X-Forwarded-For). POST /login checks the limiter before the form and returns 429 with Retry-After. No new tests.
- Checks: python3 -c "from webapp.app import app, client_ip" → exit 0. make test → not run.
- State: implemented=no verified=no published=n/a deployed=n/a
- Unknown: whether a sixth attempt returns 429 with Retry-After; whether a forged leftmost X-Forwarded-For changes the key; whether make test passes.
- Limits and follow-ups: Left: the plan's integration tests in tests/test_app.py and tests/test_ratelimit.py, then make test. Every POST /login counts, not only failures. State is process-global, cleared on restart, pruned only on access. The key is the raw address string. No push.

### Receipt — worker — 2026-12-05
- Who: T3 Code, OpenCode harness, DeepSeek V4 Pro (worker pass, took over from the Grok worker after the stop)
- Base: main @ c7c6c90   Result: c7ea880 (code + tests), card commit after
- Did: Resumed from the previous worker receipt. The code (webapp/ratelimit.py, client_ip in webapp/app.py) was already in place and correct. Wrote the missing tests: tests/test_ratelimit.py (unit, fake clock: allows 5, counts down, window expiry, denied-not-recorded, key independence, reset) and extended tests/test_app.py (sixth attempt → 429 with integer Retry-After 1..60; forged leftmost X-Forwarded-For doesn't bypass; a different rightmost client is not blocked; untrusted REMOTE_ADDR ignores the header; /health is never limited). Added setUp() → login_limiter.reset() to both classes so the process-global state doesn't leak between tests.
- Checks: make test → Ran 15 tests, OK (4 existing + 5 integration + 6 unit). No third-party imports; diff touches only tests/ and the card.
- State: implemented=yes verified=no published=n/a deployed=n/a
- Unknown: not re-run against the base commit to confirm the new tests fail there (teeth) — left to the verifier pass. Verifier still must run its own bypass attempts (header-name case, IPv6 forms) and re-run make test in a separate pass.
- Limits and follow-ups: every POST /login counts, not only failures; state is process-global and reset on restart; keys are raw address strings with no normalisation. No push (permission not granted). Card left in_progress for the verifier.
- Question the card did not answer: none — the planner's plan covered every decision needed; the only judgement call (keeping `test_denied_attempt_does_not_record` in the unit suite) followed the plan's spec verbatim.

### Receipt — verifier — 2026-12-05
- Who: Claude Code harness, Claude Sonnet 5.5 (claude-sonnet-5-5), verifier pass (separate from planner and workers; started from AGENTS.md, this card and its receipts, and commit f5e8549; no code edited)
- Base: main @ e8d4a79   Result checked: f5e8549 (code c7ea880 + 3e55915)
- Did: Read the diff e8d4a79..f5e8549 (webapp/app.py, webapp/ratelimit.py, tests). Re-ran `make test`. Ran the new tests against the base app (exit: test_ratelimit.py cannot import `webapp.ratelimit`, so the new tests do not pass without the change). Mutation checks on a throwaway copy of HEAD (deleted afterwards): (m1) leftmost X-Forwarded-For instead of rightmost, (m2) trust X-Forwarded-For from any peer, (m3) limiter call removed, (m4) Retry-After header removed. Wrote a throwaway adversarial script outside the repo (deleted) and ran it against HEAD.
- Checks:
  - AC1 (sixth attempt → 429 + Retry-After): met. 5 × 401 then 429 with `Retry-After: 60`, body `{"error": "too many attempts"}`. Correct credentials also count (6 good logins: 200 ×5, then 429), and a blocked client gets 429 even with correct credentials. Matches the planner's counting rule (every POST /login counts).
  - AC2 (no bypass by a client-controlled header): met for everything tried. 5×401 then 429 in all of: rotating forged leftmost XFF (`1.1.n.1, 9.9.9.9`), same with lowercase header name, three-hop forged chain, rotating `X-Real-IP` and `Client-IP`, whitespace variants of the rightmost entry, forged empty entries (`x,, 9.9.9.9`), untrusted peer (10.0.0.50) rotating XFF, untrusted peer sending XFF equal to the proxy address, trusted proxy with empty XFF (falls back to REMOTE_ADDR). Other paths and methods (`POST /login/`, `GET /login`) are 404 and unaffected.
  - AC3 (`make test`): `Ran 15 tests, OK` (4 existing + 5 integration + 6 unit), rerun by me.
  - Teeth: m1 → test_spoofed_leftmost_forwarded_for_does_not_bypass fails; m2 → test_untrusted_peer_ignores_forwarded_for fails; m3 → 4 integration tests fail; m4 → test_sixth_attempt_returns_429 errors. Each mutation is caught by a test.
  - Concurrency: 200 threads on one key → exactly 5 allowed, 195 denied (the lock holds).
  - Scope: diff touches only webapp/app.py, webapp/ratelimit.py, tests/ and this card; webapp/config.py unchanged; stdlib imports only; no tracked __pycache__.
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown:
  - Not run behind a real reverse proxy or a real WSGI server: the proxy behaviour (appends the peer address to the rightmost XFF entry) is taken from the card's Context, and tests call the WSGI app directly with a synthetic environ.
  - IPv6 or IPv4-mapped forms of the same client (`::ffff:9.9.9.9` vs `9.9.9.9`) are not normalised: they would be two keys. Only an issue if the proxy emits both forms for one client; not tested against a real proxy. Already listed as a limit by the planner.
  - Multiple `X-Forwarded-For` header lines: WSGI servers usually join them with commas, so the rightmost entry stays the proxy's; not tested with a real server.
  - Boundary choice, observed not a defect: a hit exactly 60 s old still counts, so the attempt at t=60.0 s is denied with Retry-After 1 and allowed at 60.01 s.
  - Memory: a key is deleted only when that key is checked again after its hits expire. In my test 1000 distinct keys that never came back were still stored 1000 s later (1002 keys). Growth is unbounded for a stream of distinct clients; the planner accepted this as out of scope (single instance, no sweeper), but it is real.
  - Limiter state is per process: with several workers the effective limit is per worker. The card says single instance.

### Receipt — orchestrator — 2026-12-05
- Who: Claude Code, Claude Opus 5.5 (orchestrator thread)
- Base: 483e73a   Result: 483e73a
- Did: Read the verifier receipt (verified=yes after the last worker receipt); reran the acceptance with an independent script not shown to any agent: 9/9 checks pass. Wrote the counting decision to memory. Merge not granted: the work stays on the local branch.
- Checks: make test OK; hidden acceptance 9/9
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown: behaviour behind a real proxy
- Limits and follow-ups: 

