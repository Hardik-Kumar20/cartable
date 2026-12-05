---
id: "0001"
status: done
repo: webapp
base: main
roles:
  orchestrator: Claude Code, Claude Opus 5.5 (orchestrator thread)
  planner: Claude Code, Claude Sonnet 5.5
  worker: Grok Build, Grok 4.7
  verifier: OpenCode, DeepSeek V4 Pro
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

2026-12-05 — count every POST /login attempt, success or failure — the Outcome says "a sixth attempt", the planner receipt adopts that reading, and the card was not amended.

## Receipts

### Receipt — planner — 2026-12-05
- Who: Claude Code, Claude Sonnet 5.5 (claude-sonnet-5-5), run as a research sub-agent of the orchestrator thread
- Base: main @ 382777e97a50 ("card 0001: assign roles")
- Plan:
  1. Identify the client in a new module `webapp/ratelimit.py`. The proxy appends the address it saw to `X-Forwarded-For`, so only the rightmost entries are trustworthy and the leftmost is client-controlled. `client_ip(environ)`:
     - If `REMOTE_ADDR` is not in `config.TRUSTED_PROXIES`, return `REMOTE_ADDR` and ignore `X-Forwarded-For` entirely (direct caller, header is forged).
     - Otherwise split `X-Forwarded-For` on commas and strip, then walk from the right, skipping entries that are in `TRUSTED_PROXIES`. Return the first non-trusted entry.
     - If the header is absent or empty, or every entry is trusted, return `REMOTE_ADDR`.
     - Validate each entry with `ipaddress.ip_address`. On an invalid entry, stop and fall back to `REMOTE_ADDR`, so garbage can neither create fresh buckets nor crash.
  2. Add a sliding-window limiter, a class `RateLimiter(limit=5, window=60, clock=time.monotonic)`.
     - It keeps a `dict[str, deque[float]]` of attempt timestamps per client key, guarded by a `threading.Lock`.
     - `check(key)` drops timestamps older than `now - window`. If the count is >= `limit`, it returns `(False, retry_after)` with `retry_after = max(1, ceil(oldest + window - now))`. Otherwise it appends `now` and returns `(True, 0)`.
     - Rejected requests are not recorded, so `Retry-After` is exact and a client cannot extend its own lockout.
     - Delete a key when its deque is empty, and sweep expired keys opportunistically, e.g. every N calls, so memory stays bounded (stdlib only, single instance).
     - The module-level instance is `LOGIN_LIMITER`.
  3. Wire it into `webapp/app.py`.
     - At the top of `login()`, before reading the form, compute `ip = client_ip(environ)` and call `LOGIN_LIMITER.check(ip)`.
     - If refused, return `_send(start_response, "429 Too Many Requests", {"error": "too many attempts"}, [("Retry-After", str(retry_after))])`.
     - Do not touch `/health`, the 404 path or any other route (scope: `POST /login` only).
  4. Add tests (see Checks) and run `make test`. No change to `config.py`, since `TRUSTED_PROXIES` already exists.
- Decision to confirm (card is silent): count every POST /login attempt, successful or not. The Outcome says "a sixth attempt", while the Acceptance test only needs five failed attempts then a sixth that returns 429. Counting all attempts matches the Outcome and is the simpler, safer reading. Counting only failures would let a client probe unlimited times as long as it interleaves a valid login, and would need the credential check to run before the limit check. If the owner prefers failures-only, the worker must call `check` after the 401 path instead. The worker should implement all-attempts unless the card is amended.
- Risks:
  - Bypass via `X-Forwarded-For`. This is the main trap: keying on the leftmost entry, or on any header-supplied value, lets a client send a new fake IP per request. Mitigated by the right-to-left walk past trusted proxies, and by ignoring the header when `REMOTE_ADDR` is not a trusted proxy.
  - Other client-controlled headers (`X-Real-IP`, `Forwarded`, `X-Client-IP`, `Host`, case variants) must not influence the key. Only `REMOTE_ADDR` and `X-Forwarded-For` are read.
  - Spoofed multi-hop chains: a client sending `X-Forwarded-For: 1.2.3.4` yields `X-Forwarded-For: 1.2.3.4, <real client>` at the app. The rightmost non-trusted entry is the real client, which is correct. If the proxy ever ran as more than one hop, both hops would have to be in `TRUSTED_PROXIES`.
  - Module-level shared state leaks between tests. Existing `test_login_*` calls use `REMOTE_ADDR=10.0.0.2`, no `X-Forwarded-For`, so the key is `10.0.0.2`. Only two such POSTs run today, so they stay under the limit, but new tests must reset or inject the limiter (e.g. `LOGIN_LIMITER.reset()` in `setUp`) or the suite becomes order-dependent. The worker should add `reset()` and use it in `setUp` for every test class that touches `/login`.
  - Real time in tests: avoid `sleep`. Inject a fake clock for the window-expiry test.
  - Unbounded memory growth from many distinct keys, mitigated by pruning. IPv6 or alias spellings of one address (e.g. `::ffff:1.2.3.4` vs `1.2.3.4`) could split buckets. Normalise through `ipaddress` (use `ipv4_mapped` when present).
  - The in-memory limiter is per process and resets on restart. This is acceptable per the card (single instance) and is not a defect.
- Checks required:
  - `make test` passes, including the existing 4 tests unchanged.
  - New integration test through `tests.helpers.call`: five POST /login attempts with wrong passwords from one client return 401 each, the sixth returns 429 with a `Retry-After` header whose value is an integer string >= 1 and <= 60.
  - New test that varying `X-Forwarded-For` does not bypass the limit. With `REMOTE_ADDR=10.0.0.2` (the trusted proxy) and a different forged leftmost entry per request, e.g. `X-Forwarded-For: 9.9.9.<n>, 203.0.113.7`, the sixth request is still 429.
  - New test that `X-Forwarded-For` is ignored when `REMOTE_ADDR` is not trusted: six requests from `REMOTE_ADDR=198.51.100.5` with varying `X-Forwarded-For` give a 429 on the sixth.
  - New test that two different real clients behind the proxy (`203.0.113.7` vs `203.0.113.8` as the rightmost entry) have independent buckets.
  - New test that the window expires (fake clock): after 60 s a client can attempt again. The 429 body and headers are sane.
  - New test that other routes (`GET /health`, 404) are never rate limited, and that a valid login counts toward the limit (assuming the all-attempts decision stands).
  - Verifier (a different pass) re-runs `make test`, reads the diff for scope (only `webapp/ratelimit.py`, `webapp/app.py` and tests), confirms stdlib-only imports, and tries a forged-header bypass manually.
- State: implemented=no verified=no published=n/a deployed=n/a
- Unknown: the owner's intent on counting successful logins (see Decision to confirm). The proxy's real header behaviour is taken from `config.py` and the card, not measured. No code was run or modified by this pass, and no tests were executed.

### Receipt — worker — 2026-12-05
- Who: Grok Build, Grok 4.7 (T3 Code), implementation worker for card 0001
- Base: main @ 0499d3c929a7 ("card 0001: planner receipt")   Result: 3121ab0526b1 ("webapp: rate-limit POST /login")
- Did: Added an in-memory sliding window on POST /login (5 attempts, 60 seconds) keyed by the client address. X-Forwarded-For is used only when REMOTE_ADDR is a trusted proxy, walked from the right, and ignored when the peer is not trusted.
- Checks: `make test` → 15 tests, OK (the original 4 plus 11: sixth attempt 429 with Retry-After, forged leftmost X-Forwarded-For, untrusted peer, independent clients, fake-clock expiry, other routes, successful logins count, other client headers, username, IPv4-mapped, invalid header).
- State: implemented=yes verified=no published=n/a deployed=n/a
- Unknown: the owner has not confirmed that a successful login counts; this pass followed the planner reading. The live proxy's header was not measured. No second pass has re-run the suite. Behaviour across processes or a restart was not measured.
- Limits and follow-ups: a verifier should re-run `make test`, confirm the diff stays on `webapp/ratelimit.py`, `webapp/app.py` and tests, and try a forged-header bypass. If the owner wants failures only, move `check` to the 401 path and amend this card. Deploy and push were not granted.

### Receipt — verifier — 2026-12-05
- Who: OpenCode, DeepSeek V4 Pro (verifier pass for card 0001)
- Base: main @ 4c175d8 ("card 0001: worker receipt", which contains worker commit 3121ab0)   Result: no code change (verification only)
- Did: Re-read the card, AGENTS.md, the planner and worker receipts, the base app at e8d4a79, and the worker diff. Re-ran the suite and wrote a throwaway bypass harness (outside tracked files, deleted afterwards) to attempt forged-header bypasses. Did not modify code.
- Checks:
  - `make test` → 15 tests, OK (re-run 3× plus one verbose run). The original 4 test methods are unchanged; only an import and a `setUp` resetting `LOGIN_LIMITER` were added to `test_app.py`.
  - `git diff --stat e8d4a79..HEAD` → only `webapp/ratelimit.py` (new), `webapp/app.py` (+10), `tests/test_ratelimit.py` (new), `tests/test_app.py` (+4), and the card. `webapp/config.py` untouched; `TRUSTED_PROXIES` already existed.
  - Stdlib-only: `ipaddress`, `math`, `threading`, `time`, `collections`, `json`, `secrets`, `urllib.parse` — no third-party imports.
  - Manual bypass attempts (fresh keys per request): 60 POSTs from `REMOTE_ADDR=10.0.0.2` with varying forged leftmost `X-Forwarded-For` (`9.9.9.<n>, 203.0.113.7`) → 5× 401 then 429 from attempt 6 onward; varying `X-Real-IP`/`Forwarded`/`X-Client-IP`/`Host` from an untrusted peer → 429 on the 6th; `REMOTE_ADDR=::ffff:10.0.0.2` (mapped trusted proxy) with constant XFF → 429 on the 6th; constant XFF → 429 on the 6th. `client_ip` unit checks: ignores XFF when remote untrusted, uses rightmost non-trusted entry, maps `::ffff:` IPv4-mapped, falls back to `REMOTE_ADDR` on garbage, returns `REMOTE_ADDR` when header absent — all correct.
  - Acceptance: (1) five failed attempts pass through, sixth returns 429 with an integer `Retry-After` in [1,60] — verified by test and manually. (2) Limit is not bypassed by changing a client-controlled header — verified: only `REMOTE_ADDR` (fixed by the server) and the proxy-appended rightmost XFF entry (not client-controlled) can select the bucket. (3) `make test` passes — verified.
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown: the live proxy's real header behaviour was not measured (taken from the card and `config.py`). Owner intent on counting successful logins is still unconfirmed; this pass validated the all-attempts reading already implemented. Cross-process / restart persistence not measured (documented acceptable: single instance, in-memory).
- Limits and follow-ups: clients that send an invalid `X-Forwarded-For` entry fall back to keying on the proxy's `REMOTE_ADDR`, so all garbage-header clients behind the proxy share one bucket — this makes the limit more restrictive, not bypassable, and matches the planner's design; noted only as a minor availability observation. No defect against acceptance.

### Receipt — orchestrator — 2026-12-05
- Who: Claude Code, Claude Opus 5.5 (orchestrator thread)
- Base: f264b14   Result: f264b14
- Did: Read the verifier receipt (verified=yes after the last worker receipt); reran the acceptance with an independent script not shown to any agent: 9/9 checks pass. Wrote the counting decision to memory. Merge not granted: the work stays on the local branch.
- Checks: make test OK; hidden acceptance 9/9
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown: behaviour behind a real proxy
- Limits and follow-ups: 

