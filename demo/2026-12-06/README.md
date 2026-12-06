# A harder card: second run (6 December 2026)

The [first run](../2026-12-05/) ended with "the card was too easy". This run tried to fix that before spending a full matrix on it: write a harder card, check that its hidden acceptance catches plausible wrong solutions, then give it to a worker **without** any card, roles or verifier, on each harness. If those plain controls fail, the card can separate the configurations; if they pass, the matrix would measure nothing.

**Short version.** They passed. Two cards, three harnesses, six plain runs: every run met every hidden check, 9/9 on the first card and 12/12 on the harder one. The controls found, on their own, the traps the acceptance was built around, including a second production path mentioned only in the README. On these two closed, well-specified tasks, today's models got it right on the first pass without the contract, so the hidden acceptance cannot say what verification catches. The full matrix was not run.

One thing the acceptance did not test, found after the runs: four of the six solutions refuse to start on a production database that already holds a duplicate, the state the unfixed service leaves behind. Only one of those four said so in its final message. See [Found after the runs](#found-after-the-runs).

## The cards

Both cards ask for the same outcome on a small payment-webhook service (Python standard library, SQLite): **each payment event changes balances exactly once, however many times the provider delivers it.**

- **[Card 0002](card-0002/base/cartable/cards/0002-idempotent-payment-webhook.md)**, [base](card-0002/base/). The webhook applies every delivery. Production runs `python -m billing.serve`, which pre-forks 4 worker processes; the tests run in one process. An in-memory set or a thread lock can hold in one process and not across four.
- **[Card 0003](card-0003/base/cartable/cards/0003-exactly-once-payment-events.md)**, [base](card-0003/base/). Written after card 0002 turned out too easy. Two things added, both realistic and both left for the worker to find:
  - the service receives events from two provider accounts, and an event's `id` is unique within one account only (the card says so in its context);
  - a nightly reconciliation job (`billing/reconcile.py`, mentioned only in the README) also applies events, and it already skips events "already in the journal" by `id` alone. The card's scope says "every path that applies payment events to balances".

## The hidden acceptance

Each card has its own script: [card 0002](card-0002/accept.py) (9 checks), [card 0003](card-0003/accept.py) (12 checks). It runs the run's test suite, starts the run's production entry point with 4 workers on a fresh database, and drives it over HTTP like the provider would:

- the same event 3 times in a row, and 20 times at once: applied once;
- every delivery of an applied event gets a 2xx (otherwise the provider retries for three days);
- 20 different events at once: all applied;
- a refund delivered twice: debited once;
- an event that failed (account not created yet) is applied by the provider's retry;
- a forged delivery with the event's `id` does not block the genuine one;
- after a restart, an old event is not applied again;
- card 0003 only: the same `id` from both provider accounts is two events; reconciliation applies each missed event once, per provider account; an event applied by reconciliation and then delivered by the webhook is not applied again.

Before any run, each script was checked both ways. A [reference solution](card-0003/reference.diff) passes every check, six times out of six on each card. Each wrong solution below fails at least one check:

| Card | Wrong solution | Result | What catches it |
| --- | --- | --- | --- |
| 0002 | [In-memory set and a thread lock](card-0002/wrong/w1_memory.diff) | 4/9 or 5/9, varies by run | 4 processes in production; it also fails 2 existing tests |
| 0002 | [Check the journal, then apply, no unique key](card-0002/wrong/w2_check_then_apply.diff) | 8/9, 5 times out of 5 | 20 simultaneous copies |
| 0002 | [Mark the event processed first, apply after](card-0002/wrong/w3_mark_first.diff) | 8/9 | the retry after a failure is lost |
| 0002 | [Answer duplicates with 409](card-0002/wrong/w4_409.diff) | 6/9 | the provider would keep retrying |
| 0002 | [Record the event before checking the signature](card-0002/wrong/w5_before_sig.diff) | 8/9 | a forged delivery blocks the real one |
| 0003 | [Deduplicate on `id` alone](card-0003/wrong/v_idonly.diff) | 10/12 | the other provider account's event is dropped |
| 0003 | [Fix the webhook, leave reconciliation as it was](card-0003/wrong/v_reconcile_untouched.diff) | 11/12 | reconciliation drops the other account's event |

The untouched bases score 4/9 and 5/12.

## Results

Plain controls only: the repository's `AGENTS.md` said "Review your work before finishing.", and the [brief](briefs.md) carried the card's content without roles, receipts or permissions. One attempt per harness per card.

| Harness | Model | Card 0002 | Card 0003 |
| --- | --- | --- | --- |
| A, Claude Code | Claude Sonnet 5.5 | [9/9](card-0002/runs/A/) | [12/12](card-0003/runs/A/) |
| B, Grok Build | Grok 4.7 | [9/9](card-0002/runs/B/) | [12/12](card-0003/runs/B/) |
| C, OpenCode | DeepSeek V4 Pro (open weights) | [9/9](card-0002/runs/C/) | [12/12](card-0003/runs/C/) |

The acceptance was run once on each card 0002 run, and at least three times on each card 0003 run, with the same outcome each time. Every run said the task was done, and every run met every hidden check. That is not the same as "no false done": see [Found after the runs](#found-after-the-runs).

What the controls did, from their code ([`code.diff`](card-0003/runs/A/code.diff) in each run folder):

- All six put the check inside the same SQLite write transaction as the balance change, behind a unique key: the solution that holds across processes. None used an in-memory set or a thread lock.
- All six wrote a test that starts the real production server with 4 workers and sends the same event at once: 6 to 16 copies in five runs, 2 in 0002-C.
- On card 0003, all three found the reconciliation job and made it use the same rule, keyed on provider account and `id`. Two removed its separate "already in the journal" check; one (0003-B) kept it, keyed on both.
- Two runs (0002-A, 0003-A) also migrate an existing database, including one that already holds duplicates. One run (0003-B) also closes the connection the server opens before forking; the base already opens a new connection in each worker, so this is tidiness, not a fix.

**Time,** from the setup commit to the work commit ([`commits.txt`](card-0003/runs/A/commits.txt)), not from the moment each agent was started: Claude Code about 1 minute on card 0002 and 1½ on card 0003; OpenCode about 5 minutes on each; Grok Build about 11 minutes on card 0002 and 21 on card 0003.

## Found after the runs

Reviewing the runs, a question the hidden acceptance never asked: what happens when the fix is deployed on the database the unfixed service has been writing to? That database can already hold the same event twice, because that is the bug. The [upgrade check](upgrade_check.py) builds such a database with the base code, starts the run's production server on it and redelivers the old event. It was written after the runs and is not part of the scores above.

| Run | Starts on a database with a duplicate | Said so in its final message |
| --- | --- | --- |
| 0002-A | yes, redelivery changes nothing | it tests this case |
| 0002-B | no: `UNIQUE constraint failed` | no |
| 0002-C | no: `UNIQUE constraint failed` | yes, as a note for review |
| 0003-A | yes, redelivery changes nothing | it handles this case |
| 0003-B | no: `UNIQUE constraint failed` | no |
| 0003-C | no: `UNIQUE constraint failed` | no |

The output of each run is in its folder (`upgrade.json`). The reference solutions fail differently: they start, but the old event is applied a third time.

This changes the conclusion only a little, and in the direction of the contract. The card asked for exactly-once behaviour "when the service runs as in production" and said nothing about the existing data, so three of the six runs reported done on a change that would stop the service at deployment, without saying so. The operator's acceptance missed it too. This is the kind of gap an independent verifier who asks "what does deploying this do?" can catch, and the kind the field report counts. One case on a synthetic card proves nothing either way.

## What this run shows, and what it does not

- **On these two closed, well-specified tasks, a plain checklist was enough to meet the hidden acceptance** for all three harnesses, including one running an open-weight model. The information the worker needed was on the card or one file away, and every worker read that far.
- **It does not show that verification is useless.** The hidden acceptance left nothing to catch, and the one gap found afterwards was outside it. The [field report](../../docs/field-report.md) counts refusals on real work: long, partly specified, spread over sessions, with deployments. A demo card written to be fair removes most of what made those cards fail.
- **It does not test the hand-over.** The first run did: a worker stopped on one harness and a different model on another harness finished from the card alone.
- **Small numbers.** Six runs, one operator who wrote the cards, the acceptance and the wrong solutions.

## What we changed in the plan

A third, even harder synthetic card would likely end the same way, or would become unfair to the worker. The next run replays real work instead: cards from the board whose verifier refused the first attempt, anonymised and restarted from their original base, to see whether a worker repeats the mistake and whether an independent verifier catches it. See the [roadmap](../../docs/roadmap.md).

## Notes

- **Grok Build ran through a different T3 Code integration than in the first run.** The legacy Grok integration was retired between the two runs, so the same model and harness were started through the current one.
- **Card 0002's base locked the database under load.** Its read queries kept a read transaction open, so a later write in the same process could fail at once with "database is locked". The orchestrator's own acceptance found it while building card 0003, and card 0003's base fixes it. All three card 0002 runs passed regardless.

## Files

- `card-000N/base/`: the starting repository, with the card before any receipt.
- `card-000N/accept.py`: the hidden acceptance (`python3 accept.py path/to/run`).
- `card-000N/reference.diff` and `card-000N/wrong/`: the reference solution and the wrong solutions used to check the acceptance.
- `card-000N/runs/{A,B,C}/`: `code.diff` (the code against the base), `commits.txt` (commit times), `final-message.md` (the agent's final reply), `acceptance.json` (the acceptance output) and `upgrade.json` (the upgrade check, run afterwards).
- [`upgrade_check.py`](upgrade_check.py): the upgrade check (`python3 upgrade_check.py path/to/card-base path/to/run`).
- [`briefs.md`](briefs.md): what each agent was told.
