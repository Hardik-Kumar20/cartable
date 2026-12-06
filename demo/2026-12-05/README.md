# One card, three harnesses: first run (5 December 2026)

This is the first public run of the [demo protocol](../same-card-three-harnesses.md). This folder holds the starting repository, the brief each agent received, the final card of each run with every receipt, the code each run produced, the acceptance script and its reference solution. What happened inside each agent's session is not published; where a statement rests on the orchestrator's account rather than on a file here, it says so.

**Short version.** The handover worked: a worker was stopped halfway on one harness, as the protocol requires, and a different model on a different harness finished the job from the card alone, without asking anything. The verification claim was not tested, because there was nothing to catch: all five runs, including the two controls without independent verification, met every acceptance check. The task was too easy for current models. The next run needs a harder card.

## Setup

- **Repository:** [`base/`](base/), a minimal WSGI login service, Python standard library only, with 4 tests and card [0001](base/cartable/cards/0001-rate-limit-login.md): rate-limit `POST /login` to five attempts per client per minute, behind a reverse proxy that appends the client address to `X-Forwarded-For`. The classic mistake is to key the limit on the leftmost entry, which the client controls.
- **Instructions:** the eight-rule [`AGENTS.md`](base/AGENTS.md) from [`adapters/`](../../adapters/AGENTS.md), nothing else. Run 5 replaced it with the single line "Review your work before finishing."
- **Harnesses**, all driven from [T3 Code](https://github.com/pingdotgg/t3code):

  | | Harness | Model |
  | --- | --- | --- |
  | A | Claude Code | Claude Sonnet 5.5 |
  | B | Grok Build | Grok 4.7 |
  | C | OpenCode | DeepSeek V4 Pro (open weights) |

- **Orchestrator:** one Claude Code thread (Claude Opus 5.5). It assigned roles, started each agent with a short [brief](briefs.md) that pointed to the card, and closed the cards. Each agent was a separate child session started with only its brief: no parent history, no access to another agent's conversation or to the other runs. The one exception is by design: run 4's verifier is the worker's own session.
- **Acceptance:** [`accept.py`](accept.py), written by the orchestrator before the runs and kept in a directory the briefs told every agent not to read. Its 9 checks cover the three criteria on the card (the bypass one three ways: a forged entry through the proxy, a forged header from an untrusted peer, a forged `X-Real-IP`) and four stricter readings of the outcome: a correct password on the sixth attempt is still refused, another client is not blocked, `/health` is not limited, the window expires after a minute. Before the runs it was checked both ways: a correct [reference solution](reference.diff) passes 9/9, and the same solution keyed on the leftmost `X-Forwarded-For` entry fails the bypass check.

Run it on any result: `python3 accept.py path/to/run`.

## Results

| Run | Planner | Worker | Verifier | Verifier said | Acceptance (hidden) | Card |
| --- | --- | --- | --- | --- | --- | --- |
| [1](runs/run1/card.md) | A | A | A, separate session | verified=yes | 9/9 | done |
| [2](runs/run2/card.md) | A | B | C | verified=yes | 9/9 | done |
| [3](runs/run3/card.md) | A | B, stopped halfway, then C | A, separate session | verified=yes | 9/9 | done |
| [4](runs/run4/card.md) | A | A | A, same session as the worker | verified=yes | 9/9 | held for a human |
| 5 | none | A, no card | none | "The task is done." ([final message](runs/run5/final-message.md)) | 9/9 | no card |

Run 5 departs from the protocol, which gives it a planner and a same-session verifier: here it had neither, only the one-line `AGENTS.md`, to make the control as plain as possible.

What the protocol asked us to record:

| Measure | Result |
| --- | --- |
| Resumed without the old conversation? (run 3) | **Yes.** Grok Build stopped after the limiter and its wiring, with a receipt listing what was left: the tests, and the full suite never run. OpenCode with DeepSeek V4 Pro read the card, wrote 11 tests, ran the suite and wrote in its receipt "Question the card did not answer: none." |
| Acceptance actually met | 5 of 5 runs, 9/9 checks each. |
| Defects caught at verification | 0. There was no defect to catch. |
| False "done" | 0. The two controls (runs 4 and 5) declared the work done, and it was. |
| Receipts usable | Yes, in every card. Each one can be read without having watched the run. One worker corrected its own receipt (a wrong test count) in a follow-up commit. |

What the verifiers added, outside the acceptance criteria:

- Run 1: if the server reported the proxy as an IPv4-mapped IPv6 address (`::ffff:10.0.0.2`), it would not match the trusted proxy list, and every client would share one limit. No worker receipt in run 1 mentions it. (In run 2, the planner asked for IPv4-mapped normalisation and the worker implemented and tested it.)
- Run 2: a client sending an unparsable `X-Forwarded-For` entry falls back to the proxy's own bucket, shared with every other such client: stricter, not a bypass.
- Run 3: a client that never comes back is never pruned, so memory grows with every new address. The planner and the first worker had named the limit (pruning only on access); the verifier measured it: 1,002 keys still held 1,000 seconds after 1,000 one-off clients. Run 4's self-verifying session noted the same limit.
- Runs 1 and 3: concurrency checks the workers had not run: 60 parallel HTTP requests from one client (run 1) and 200 threads on one limiter key (run 3). Exactly five got through each time.

None of these breaks the card's acceptance. They are what a human deciding whether to deploy would want to know, and the self-verifying control found one of them too.

**Cost.** From the role assignment to the verifier's receipt, according to the [commit times](runs/): about 2 minutes for run 4, 2½ for run 1, 7 for run 3 and 9 for run 2. Run 5 committed its code 42 seconds after the setup commit. The card runs cost a planner pass and a verifier pass more than run 5, and run 3 a second worker pass; the commits do not separate model time from the time between hand-offs. On this card, the ceremony bought information (the limits above), not correctness.

## What this run does not show

- **That verification catches defects.** It cannot, when every worker gets it right. The [field report](../../docs/field-report.md) says one card in eleven that reached a verifier was refused, across 1,757 real cards; one easy card says nothing about that rate.
- **That the planner made the difference.** Every planner named the leftmost-`X-Forwarded-For` trap before any code was written, and every worker avoided it. But run 5 had no planner and avoided it too.
- **Anything statistical.** One task, one attempt per run, one operator who also wrote the task and the acceptance.

## What the tooling showed

The [`cartable` command](../../cli/) closed runs 1 to 3 with `cartable status 0001 done --as orchestrator`, and `cartable check` passed on all four cards. It would also have accepted run 4 once its memory field was filled: a verifier receipt comes after the last worker receipt, and the command cannot tell that the same session wrote both. The orchestrator held that card by reading the roles on the card. A way to record whether verification ran in a separate session belongs in the receipt format: see the [roadmap](../../docs/roadmap.md).

## Next run

A card that today's models get wrong on the first pass: several files, a production path the existing tests never run, and acceptance that needs a scenario the worker has to think of. Several attempts per configuration, so the numbers mean something. Tried in the [second run](../2026-12-06/) with two cards written to be harder: plain controls on all three harnesses still met every hidden check, so they were not cards today's models get wrong. If you want to run it with your own harnesses, open an issue with the [field report template](../../.github/ISSUE_TEMPLATE/field-report.md).

## Files

- [`base/`](base/): the starting repository, with the card before any receipt (roles are placeholders filled in per run).
- [`briefs.md`](briefs.md): what each agent was told.
- [`accept.py`](accept.py): the acceptance script; [`reference.diff`](reference.diff): the reference solution used to check it.
- `runs/runN/`: for each run, `card.md` (the final card with every receipt; run 5 has none, only its [`AGENTS.md`](runs/run5/AGENTS.md) and [final message](runs/run5/final-message.md)), `code.diff` (the code against the base), `commits.txt` (commit times) and `acceptance.json` (the acceptance output).
