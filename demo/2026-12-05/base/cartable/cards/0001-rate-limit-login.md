---
id: "0001"
status: ready
repo: webapp
base: main
roles:
  orchestrator: ROLE_ORCHESTRATOR
  planner: ROLE_PLANNER
  worker: ROLE_WORKER
  verifier: ROLE_VERIFIER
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
