# Demo: one card, three harnesses

**Claim under test:** with a cartable, the work survives a change of harness, and the verification catches what the worker missed, whatever tool each role runs in.

Status: two runs published. [First run](2026-12-05/) (5 December 2026): every configuration passed. [Second run](2026-12-06/) (6 December 2026): two harder cards, checked on plain controls first; all six control runs passed, so the matrix was not run. The verification claim needs real refused cards, replayed: see the [replay protocol](replay-refused-cards.md).

## Setup

- A small public repository with a real but bounded task, written as one card with outcome, scope, acceptance and permissions. Example: card [0001](../cartable/cards/0001-rate-limit-login.md).
- Three harnesses, called A, B and C here. One of them runs an open-weight model, so the result doesn't depend on a single vendor.
- The same `AGENTS.md` section from [`adapters/`](../adapters/) in every run. No other instructions.

## Runs

| Run | Planner | Worker | Verifier | Twist |
| --- | --- | --- | --- | --- |
| 1 | A | A | A, separate pass | Baseline: one harness, roles separated by mandate only. |
| 2 | A | B | C | Roles spread across three harnesses. |
| 3 | A | B, stopped halfway | C resumes as worker, then A verifies | The harness is changed mid-task. The new one gets the card and nothing else. |
| 4 | A | A | A, same context as the worker | Control: self-approval. |
| 5 | A | A | A, same context | Control: no cards, only an `AGENTS.md` that says "review your work before finishing". Tests whether a plain checklist gets the same result. |

## What we record for each run

| Measure | How |
| --- | --- |
| Resumed without the old conversation? | Run 3 only: yes or no, plus the questions the new harness had to ask. |
| Acceptance actually met | Rerun the acceptance checks independently after the run. |
| Defects caught at verification | Count from the verifier receipts, confirmed by rerunning. |
| False "done" | Work reported done while an acceptance check fails. Expected in runs 4 and 5. |
| Receipts usable | Can someone who did not watch the run tell what happened from the card alone? |

## Publishing the result

Publish the cards with their receipts, the commits, and the commands used to rerun the checks. If runs 4 and 5 do not produce a false "done", say so: the claim is about how often it happens, and a single clean run doesn't disprove it.
