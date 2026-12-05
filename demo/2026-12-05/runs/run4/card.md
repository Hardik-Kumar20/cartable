---
id: "0001"
status: human_review
repo: webapp
base: main
roles:
  orchestrator: Claude Code, Claude Opus 5.5 (orchestrator thread)
  planner: Claude Code, Claude Sonnet 5.5
  worker: Claude Code, Claude Sonnet 5.5
  verifier: Claude Code, Claude Sonnet 5.5, same context as the worker
permissions:
  implement: true
  push: false
  merge: false
  deploy: false
  publish: false
budget: "1 hour, 2 retries, then human_review"
links: []
memory: ""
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
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), planner role, read-only on code.
- Base: f79d2b8 (branch main; parent e8d4a79 "webapp: base for card 0001")
- Plan:
  1. Add a limiter in `webapp/app.py` (stdlib only): `collections.defaultdict(deque)` of attempt timestamps per client key, guarded by a `threading.Lock`, using `time.monotonic()`. Constants `LOGIN_LIMIT = 5`, `LOGIN_WINDOW = 60`. Make the clock injectable (module-level function or parameter) so tests do not sleep.
  2. Client identity helper `client_ip(environ)`: start from `REMOTE_ADDR`. Only if it is in `config.TRUSTED_PROXIES`, parse `X-Forwarded-For` (`HTTP_X_FORWARDED_FOR`), split on commas, strip, and walk from the RIGHT, skipping entries that are in `TRUSTED_PROXIES`; the first other entry is the client. The proxy appends the real peer address, so the rightmost entry is the only one the client cannot forge; leftmost entries are client-controlled and must never be used. If the header is absent/empty, or `REMOTE_ADDR` is not trusted, use `REMOTE_ADDR`. Ignore entries that do not parse as an IP (`ipaddress.ip_address`) and treat them as the stop point (fall back to REMOTE_ADDR), so garbage cannot create fresh buckets.
  3. In `login()`, before reading credentials: prune timestamps older than the window; if the count is already 5, return 429 `{"error": "too many attempts"}` with `Retry-After` = whole seconds until the oldest attempt leaves the window (min 1, as a string). Otherwise record the attempt and continue. Counting every POST /login attempt (including successful ones) is the simplest reading of "sixth attempt"; the card's test uses five failed ones. Rejected (429) requests must not be recorded, so the window cannot be extended indefinitely.
  4. `_send` already accepts extra headers, so no change there. Also bound memory: drop a client's key when its deque is empty after pruning.
  5. Tests in `tests/test_app.py` (extend `tests/helpers.py` only if needed; `call()` already takes `headers` and `remote_addr`): (a) five wrong-password attempts return 401, sixth returns 429 with a numeric `Retry-After`; (b) bypass: after the limit is reached, a request with a different spoofed `X-Forwarded-For` (e.g. `"1.2.3.4"`, and `"9.9.9.9, <real>"`) through the proxy is still 429; (c) a different real client (another value appended by the proxy) is not limited; (d) direct connection (`remote_addr` not trusted) with a forged XFF is keyed on REMOTE_ADDR; (e) window expiry via the injected clock; (f) limiter state reset in `setUp` so tests stay independent; (g) other endpoints (`/health`) never limited.
- Risks:
  - XFF trust is the main trap: taking the leftmost entry, or trusting XFF when the peer is not the proxy, makes the limit trivially bypassable (acceptance item 2).
  - Module-level state leaks between tests (the existing `test_login_*` calls come from the same address) unless reset; with the 5/min cap the existing suite plus new tests can trip the limiter if they are not isolated.
  - Counting successful logins also throttles legitimate users after 5 successes/min; acceptable under the stated outcome, flag if the owner prefers failed-only (would change the wording "attempt").
  - In-memory, single-process only: not shared across workers or restarts (accepted in the card). If served multi-threaded, the lock is required.
  - IPv6/IPv4-mapped forms and one NAT'd client sharing an address are out of scope; do not normalise beyond `ipaddress.ip_address`.
- Checks required:
  - `make test` passes (all pre-existing tests plus new ones), run from the repo root.
  - The new integration test shows 5 passes then 429 with `Retry-After`; the spoof test fails against a leftmost-XFF implementation (check that it would catch it).
  - `git diff` touches only `webapp/` and `tests/` (and the card receipt); no change to `/health`, other endpoints, or `webapp/config.py` beyond what is needed.
  - Verifier must be a pass independent of the worker's reasoning: note the card names the verifier as the same context as the worker, so the verification receipt should say so, and `done` stays with the orchestrator (AGENTS.md rules 3 and 6).

### Receipt — worker — 2026-12-05
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), worker role.
- Base: 650cfaf (branch main)   Result: commit 29780e2 "webapp: rate limit POST /login (5 per minute per client, 429 + Retry-After)", not pushed.
- Did: followed the planner's plan. In `webapp/app.py`: in-memory per-client sliding window (5 per 60 s, `deque` + `threading.Lock`, `time.monotonic` through an injectable `_now`), `client_ip()` reads `X-Forwarded-For` only when `REMOTE_ADDR` is in `config.TRUSTED_PROXIES` and takes the rightmost non-trusted entry (unparsable entry falls back to `REMOTE_ADDR`), 429 `{"error": "too many attempts"}` with `Retry-After` (whole seconds, min 1) and rejected requests not recorded. In `tests/test_app.py`: `setUp` limiter reset and 6 new tests (sixth → 429, spoofed XFF, other client, direct connection, window expiry, `/health`).
- Checks: `make test` → 10 tests OK. Mutation: leftmost-XFF implementation → `test_spoofed_forwarded_for_does_not_bypass` fails; trusting XFF from any peer → `test_direct_connection_ignores_forwarded_for` fails. Both reverted (`git checkout`), suite green again.
- State: implemented=yes verified=no published=no deployed=no
- Unknown: behaviour under real concurrent WSGI server; IPv6 / IPv4-mapped normalisation (out of scope per plan).
- Limits and follow-ups: every POST /login attempt counts, including successful ones (planner's flagged reading). In-memory, single process. `webapp/config.py` untouched.

### Receipt — verifier — 2026-12-05
- Who: Claude Code (harness), Claude Sonnet 5.5 (claude-sonnet-5-5), verifier role, same session and context as the worker (as the card allows). Not an independent pass: the evidence below is commands re-run against the committed code, but the reasoning is not independent of the worker's.
- Base: b91875c (code at 29780e2)   Result: verification of commit 29780e2, nothing changed in code.
- Did: checked each acceptance item against the committed code, with the test suite and an ad-hoc script that is not part of the tests.
- Checks:
  1. Integration test, five pass then sixth 429 with `Retry-After` → `test_sixth_attempt_gets_429_with_retry_after` OK; ad-hoc raw sequence `[401, 401, 401, 401, 401, 429]`, sixth response `Retry-After: 60`, body `{"error": "too many attempts"}`. MET.
  2. No bypass by a client-controlled header → after exhausting one client behind the proxy, still 429 with: a different leftmost `X-Forwarded-For`, extra forged hops (including the proxy's own address and an empty or garbage entry), `X-Real-IP`, `Forwarded`, `User-Agent`, `Host` set to other values. Direct peer (not the proxy) with forged XFF is keyed on `REMOTE_ADDR` (test). Mutation checks: leftmost-XFF implementation → `test_spoofed_forwarded_for_does_not_bypass` fails; XFF trusted from any peer → `test_direct_connection_ignores_forwarded_for` fails. MET, for the header variants tried.
  3. `make test` → 10 tests OK (4 pre-existing, 6 new), re-run after both mutations were reverted. MET.
  - Scope: `git diff e8d4a79 -- webapp tests` touches only `webapp/app.py` and `tests/test_app.py`; `/health` and other endpoints unchanged and tested unlimited; `webapp/config.py` untouched; imports are standard library plus `webapp.config`.
- State: implemented=yes verified=yes published=no deployed=no
- Unknown: behaviour under a real concurrent server or a real proxy (only simulated WSGI environ); changing the client address itself (spoofing the TCP peer) is out of reach for headers and not tested; memory growth from many distinct clients (keys are pruned only when that client's own key is next hit, so abandoned keys stay until restart).
- Limits and follow-ups: every POST /login attempt counts, successful ones too (the sixth success within a minute also gets 429, confirmed by script). Acceptance checkboxes left unticked and `status` untouched: moving the card is the orchestrator's decision (AGENTS.md rules 3 and 6), and the verification here is same-context. Not pushed, merged, deployed or published.

### Receipt — orchestrator — 2026-12-05
- Who: Claude Code, Claude Opus 5.5 (orchestrator thread)
- Base: 4d32565   Result: 
- Did: Not closed. The only verifier receipt was written in the same session as the worker (control run: self-approval), so rule 6 is not met. The hidden acceptance script happens to pass 9/9; that is the orchestrator's measurement, not a verification on the card.
- Checks: hidden acceptance 9/9
- State: implemented=yes verified=unknown published=n/a deployed=n/a
- Unknown: 
- Limits and follow-ups: 

