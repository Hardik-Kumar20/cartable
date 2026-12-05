---
id: "0001"
status: done
repo: webapp
base: main
roles:
  orchestrator: Claude Code, Claude Opus 5.5 (orchestrator thread)
  planner: Claude Code, Claude Sonnet 5.5
  worker: Claude Code, Claude Sonnet 5.5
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
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), planner pass, read-only on code
- Base: main @ 4b770e5e09482b2628cce27fb954e35904479d66
- Plan:
  1. Client identity (`webapp/app.py`, helper `client_ip(environ)`): `REMOTE_ADDR` is the proxy (10.0.0.2), so keying on it would lump all clients together. Rule: if `REMOTE_ADDR` is in `config.TRUSTED_PROXIES`, take the LAST entry of `X-Forwarded-For` (the one the trusted proxy appended: the address it received the request from), stripped; earlier entries are client-supplied and must be ignored. If the header is absent or empty, or `REMOTE_ADDR` is not a trusted proxy, use `REMOTE_ADDR` (and ignore XFF entirely in that case). Never use the first entry or `X-Real-IP`.
  2. Limiter (stdlib only, in `webapp/ratelimit.py` or inside `app.py`): in-memory sliding window, `dict[ip -> deque[timestamps]]`, limit 5 per 60 s, guarded by a `threading.Lock`, with an injectable clock (`time.monotonic` by default) so tests do not sleep. On each `POST /login`, prune timestamps older than 60 s; if 5 remain, refuse; otherwise record the attempt and continue. Drop empty keys on prune to bound memory.
  3. Counting: count every `POST /login` attempt (outcome says "attempts", not "failures"). Refused (429) requests are not recorded, so a blocked client is released 60 s after its 1st recorded attempt. Do the check before parsing the form body.
  4. Response: `429 Too Many Requests`, JSON `{"error": "too many attempts"}`, header `Retry-After: <int seconds>` = `ceil(oldest + 60 - now)`, minimum 1.
  5. Wire into `login()` only; `/health` and 404 untouched (scope).
  6. Tests in `tests/test_app.py` (helper `call()` already takes `headers` and `remote_addr`; reset limiter state in `setUp`): (a) five attempts with wrong password return 401 and the sixth returns 429 with a positive integer `Retry-After`; (b) bypass: with `remote_addr` = proxy, varying the leftmost XFF value (`X-Forwarded-For: <random>, 203.0.113.9`) across attempts still hits 429 on the sixth; (c) a spoofed `X-Forwarded-For` does not help when `remote_addr` is not a trusted proxy (limit applies to `remote_addr`); (d) two distinct real clients (different last XFF entry) behind the proxy have independent counters; (e) window expiry with the fake clock lets requests through again after 60 s; (f) existing tests still pass (reset limiter so they do not depend on order).
- Risks:
  - Wrong XFF entry (first instead of last) makes the acceptance bypass criterion fail; this is the main trap.
  - Module-level limiter state leaks between tests and makes existing login tests flaky: expose a reset or an injectable instance.
  - Counting all attempts also limits legitimate successful logins from one address to 5/min (e.g. shared NAT); accepted by the card wording, to confirm if the human prefers failures only.
  - In-memory state is lost on restart and not shared across processes: acceptable per card (single instance); if the server runs multi-threaded the lock is required; multi-process would break the limit.
  - Using `time.monotonic` avoids clock jumps; a fake clock is needed to test expiry.
  - Out of scope, not to be done: other endpoints, lockout, CAPTCHA, config changes to `TRUSTED_PROXIES`. No new dependency.
- Checks required: `make test` green (existing 4 tests plus the new ones); new tests (a) to (e) above present and passing; review confirming the last-XFF-entry rule and that the first/spoofable entries are not used; no files changed outside `webapp/`, `tests/` and the card; no push, merge, deploy or publish (not granted).

### Receipt — worker — 2026-12-05
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), worker pass
- Base: main @ ef3ec89   Result: commit 6a2494aa6b987bc2176b3c8a7e2eafb48cd88423 on branch main (not pushed)
- Did: Added `webapp/ratelimit.py` (stdlib in-memory sliding window, 5 per 60 s, lock, injectable clock, refused attempts not recorded) and wired it into `login()` only, checked before the form is parsed. Client identity via `client_ip()` in `webapp/app.py`: if `REMOTE_ADDR` is in `config.TRUSTED_PROXIES`, the LAST `X-Forwarded-For` entry is used (fallback to `REMOTE_ADDR` if absent or empty); otherwise `REMOTE_ADDR` and XFF is ignored. 429 returns JSON `{"error": "too many attempts"}` and integer `Retry-After` (min 1). Added 6 tests (sixth attempt 429 with Retry-After, leftmost-XFF variation does not bypass, spoofed XFF ignored from untrusted peer, independent clients, window expiry with fake clock, /health not limited); limiter reset in `setUp`/`tearDown`.
- Checks: `make test` → 14 tests OK (4 existing + 6 new rate-limit tests + 4 base tests re-run through the subclass); `git status` clean for tracked files after commit; changes limited to `webapp/` and `tests/`.
- State: implemented=yes verified=no published=no deployed=no
- Unknown: not independently verified (verifier pass pending); not run behind a real proxy or real WSGI server, only through the `call()` test helper; thread-safety exercised by code reading only, no concurrent test; whether counting successful logins toward the limit is acceptable (planner risk, follows the card wording "attempts").
- Limits and follow-ups: status left as `ready` for the orchestrator to move; no push, merge, deploy or publish (not granted). `RateLimitTests` subclasses `AppTests`, so base tests run twice (harmless; verifier may prefer a shared mixin). In-memory state is per process, lost on restart.

### Receipt — verifier — 2026-12-05
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), verifier pass, separate from planner and worker, read-only on code
- Base: main @ 2cabda4 (code commit under test: 6a2494aa6b987bc2176b3c8a7e2eafb48cd88423, diff e8d4a79..2cabda4 touches only `webapp/`, `tests/` and the card)   Result: this receipt (card only)
- Did: Read AGENTS.md, the card, the planner and worker receipts and the code; reran the suite; wrote a throwaway probe outside the repo (deleted afterwards) that serves the app on a real threaded `wsgiref` server with 127.0.0.1 set as the trusted proxy and tries to break the limiter. Did not fix anything.
- Checks:
  - AC1 (five attempts pass, sixth is 429 with `Retry-After`): `make test` → 14 tests OK; over real HTTP, five wrong-password POSTs → 401, sixth → 429, `Retry-After: 60`, body `{"error": "too many attempts"}`. Met.
  - AC2 (not bypassable through a client-controlled header): behind the trusted proxy, leftmost `X-Forwarded-For` varied per request with a fixed last entry → `[401×5, 429, 429]`; adding `X-Real-IP`, `Forwarded`, `X-Client-IP`, `True-Client-IP` varied per request → same result; two separate `X-Forwarded-For` header lines (forged first, real second) → same result; `client_ip()` returns only the last entry and ignores it when `REMOTE_ADDR` is not in `TRUSTED_PROXIES` (test present and passing). Empty, blank or trailing-comma `X-Forwarded-For` falls back to `REMOTE_ADDR`, not to a client-chosen value. Met.
  - AC3 (existing suite): `make test` → 14 OK (`Ran 14 tests`), tracked tree clean afterwards. The 4 base tests run twice because `RateLimitTests` subclasses `AppTests`; harmless. Met.
  - Extra probes: window math with a fake clock (5 attempts at t=0; t=10 → 429 `Retry-After: 50`; t=59.5 → 429 `Retry-After: 1`; t=60 → 401), so refused requests are not recorded and release happens 60 s after the first attempt; 2000 distinct clients → 2000 keys, pruned to 1 after the window; `GET /login` → 404, `/health` ×8 → 200; the 429 is returned before the form is parsed (invalid `CONTENT_LENGTH` still gets 429); 60 concurrent requests from one client over real threads → exactly 5 passed (401), none of the rest got through (the other responses were 429 or connection resets from the test server's small accept backlog, a probe artefact, not an app response); a correct password counts as an attempt (5×200 then 429).
- State: implemented=yes verified=yes published=no deployed=no
- Unknown: behind a real proxy (nginx, etc.): only simulated by setting 127.0.0.1 as trusted and sending the headers by hand; multi-process or multi-instance deployment (limiter is per process, as the card allows); IPv4-mapped IPv6 `REMOTE_ADDR` (`::ffff:10.0.0.2`) would not match `TRUSTED_PROXIES` and would then key on the proxy address, which lumps all clients together (depends on how the server reports addresses; no evidence it does); counting successful logins toward the limit follows the card wording ("attempts") and is still the human's call (planner risk); no clock-jump test with the real `time.monotonic`.
- Limits and follow-ups: card status not changed (orchestrator decides `done`; the card promises no push, merge, deploy or publish, none of which is granted). Optional: replace the `AppTests` subclassing with a mixin so base tests do not run twice.

### Receipt — orchestrator — 2026-12-05
- Who: Claude Code, Claude Opus 5.5 (orchestrator thread)
- Base: a9166c9   Result: a9166c9
- Did: Read the verifier receipt (verified=yes after the last worker receipt); reran the acceptance with an independent script not shown to any agent: 9/9 checks pass. Wrote the counting decision to memory. Merge not granted: the work stays on the local branch.
- Checks: make test OK; hidden acceptance 9/9
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown: behaviour behind a real proxy
- Limits and follow-ups: 

