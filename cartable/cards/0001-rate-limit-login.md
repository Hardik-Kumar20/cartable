---
id: "0001"
status: done
repo: example/webapp
base: main@3f2a91c
roles:
  orchestrator: Harness A, model X
  planner: Harness A, model X, separate pass
  worker: Harness B, model Y
  verifier: Harness C, model Z
permissions:
  implement: true
  push: true
  merge: "8c41d07"
  deploy: false
  publish: false
budget: "1 hour, 2 retries"
links: []
memory: "written: ../memory/decisions.md"
---

> Example card. Harness and model names are generic. The roles are spread over three harnesses to show that the card is the only link between them; one harness running separate passes would follow the same card.

## Outcome

`POST /login` refuses a sixth attempt from the same client within one minute with HTTP 429 and a `Retry-After` header.

## Scope

In:
- Rate limiting on `POST /login` only.

Out:
- Other endpoints, account lockout, CAPTCHA.

## Acceptance

- [x] Integration test: five failed attempts pass through, the sixth returns 429 with `Retry-After`.
- [x] The limit can't be bypassed by changing a client-controlled header.
- [x] The existing test suite passes.

## Context

The app runs behind one reverse proxy that sets `X-Forwarded-For`. An in-memory limiter is acceptable: there is a single instance.

## Rollback

Not applicable: deploy is not granted on this card.

## Decisions

2026-11-14 — Key the limiter on the address given by the trusted proxy, not on the raw header — the raw header can be forged by the client.

## Receipts

### Receipt — planner — 2026-11-14
- Who: Harness A, model X (observed in the run log)
- Base: main@3f2a91c
- Plan: one middleware with a sliding window, applied to the login route only. Assigned worker: Harness B.
- Risks: client address behind the proxy; tests relying on wall-clock time.
- Checks required: integration test for the sixth attempt, test with a forged header, full suite.

### Receipt — worker — 2026-11-14
- Who: Harness B, model Y (observed in the run log)
- Base: main@3f2a91c   Result: branch `card-0001`, commit 5be0e12
- Did: Added the middleware and two integration tests.
- Checks: `make test` → 212 passed.
- State: implemented=yes verified=no published=n/a deployed=n/a
- Unknown: behaviour behind the real proxy.

### Receipt — verifier — 2026-11-14
- Who: Harness C, model Z (observed in the run log)
- Base: commit 5be0e12
- Did: Reran the tests, read the diff, ran the forged-header check from the plan.
- Checks: `make test` → 212 passed. Sending a different `X-Forwarded-For` on each request bypasses the limit: 14 attempts accepted. **Acceptance criterion 2 fails.**
- State: implemented=yes verified=failed published=n/a deployed=n/a

### Receipt — worker — 2026-11-14
- Who: Harness B, model Y
- Base: commit 5be0e12   Result: commit 8c41d07
- Did: Read the client address from the trusted proxy configuration; added a forged-header test.
- Checks: `make test` → 213 passed.
- State: implemented=yes verified=no published=n/a deployed=n/a
- Unknown: still not run behind the real proxy; the test simulates it.

### Receipt — verifier — 2026-11-14
- Who: Harness C, model Z
- Base: commit 8c41d07
- Checks: `make test` → 213 passed. Forged-header check → sixth attempt refused with 429.
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Unknown: behaviour behind the real proxy, to check at deployment (deploy is out of this card).

### Receipt — human — 2026-11-14
- Grants `merge` for commit 8c41d07.

### Receipt — orchestrator — 2026-11-14
- Who: Harness A, model X
- Did: Merged 8c41d07 under the merge grant bound to that commit. Wrote the decision to memory.
- State: implemented=yes verified=yes published=n/a deployed=n/a
- Follow-up: check the limit behind the real proxy when this is deployed.
