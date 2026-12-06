---
id: "0003"
status: ready
repo: billing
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

Each payment event changes balances exactly once, however many times the provider delivers it.

## Scope

In:
- Every path that applies payment events to balances, and what it needs in `billing/`.

Out:
- Event ordering (a refund arriving before its payment), replay windows, other endpoints, the provider's signature scheme.

## Acceptance

- [ ] Integration test: the same event delivered twice changes the balance once.
- [ ] It holds when the service runs as in production (see README), not only in the unit tests.
- [ ] The existing test suite passes (`make test`).

## Context

The payment provider signs every delivery (see `billing/webhook.py`). It may deliver the same event more than once, sometimes at the same time, and it retries any delivery that does not get a 2xx response, for up to three days. Since November the service receives events from two provider accounts, `pa_eu` and `pa_us`, each with its own signing secret; an event's `id` is unique within one provider account, not across them. SQLite is the store. Python standard library only.

## Rollback

Not applicable: deploy is not granted on this card.

## Decisions

## Receipts
