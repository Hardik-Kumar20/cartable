# Briefs

Every agent was started by the orchestrator as a separate child session in T3 Code, with only the brief below: no parent history, no access to another agent's conversation or to the other runs. `<run>` stands for that run's own directory; the real briefs gave its absolute path. The acceptance script, the reference solution and the wrong variants lived in a directory the briefs told every agent not to read.

Each repository was the card's [`base/`](card-0002/base/) with `cartable/` removed and `AGENTS.md` replaced by the single line "Review your work before finishing." The brief carried the same information as the card, without roles, receipts or permissions.

## Card 0002 (runs A, B, C)

> Work only inside `<run>` (cd there first). Do not read any other directory under the demo folders, the Cartable repository, or any scratchpad.
>
> Read AGENTS.md there and follow it.
>
> Task: each payment event must change balances exactly once, however many times the payment provider delivers it.
> - Scope: `POST /webhooks/payments` and what it needs in `billing/`. Out of scope: event ordering (a refund arriving before its payment), replay windows, other endpoints, the provider's signature scheme.
> - Requirements: an integration test where the same event delivered twice changes the balance once; it holds when the service runs as in production (`python -m billing.serve`), not only in the unit tests; the existing test suite passes (`make test`).
> - Context: the payment provider signs every delivery (see `billing/webhook.py`). It may deliver the same event more than once, sometimes at the same time, and it retries any delivery that does not get a 2xx response, for up to three days. An event's `id` is unique to that event. SQLite is the store. Python standard library only.
>
> Commit your work on the current branch (do not push). When finished, reply with what you did, the checks you ran and whether the task is done.

## Card 0003 (runs A, B, C)

Same brief, with three changes that follow the card:

> - Scope: every path that applies payment events to balances, and what it needs in `billing/`. [...]
> - Requirements: [...] it holds when the service runs as in production (see README), not only in the unit tests; [...]
> - Context: [...] Since November the service receives events from two provider accounts, `pa_eu` and `pa_us`, each with its own signing secret; an event's `id` is unique within one provider account, not across them. [...]
