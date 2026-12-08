# Field report: 2,288 cards in twenty weeks

These figures come from the board that runs one person's work across several products, from 19 July to 5 December 2026. The work went through the contract described in this repository: a card with outcome, scope, acceptance and permissions, a planner, an isolated worker, an independent verifier, and human grants.

Only counts are published. No card titles, project names, people, code or receipt text leave the board.

![Cartable AI Factory — 20 weeks in production: 2,288 contracts, 160 cards refused by the verifier, and what it caught](img/field-report-ai-factory.png)

## The numbers

| | Count |
| --- | ---: |
| Cards on the board | 2,451 |
| Products and projects | 27 |
| Receipts and comments | 25,811 |
| Cards opened with a contract | 2,288 |
| ... closed as done | 1,854 |
| Cards dispatched to an isolated worker | 1,890 |
| Worker runs | 5,182 |
| Cards with a separate planner | 1,470 |
| Cards checked by an independent verifier | 1,757 |
| ... refused at least once | **160** |
| ... refused while the worker's own tests were green | **40** |
| ... fixed after the refusal, then closed | 131 |
| Changes of worker, each declared on the card with a reason | 1,268 |
| ... made because the verifier refused the previous worker | 283 |
| Grant lines posted by the human | 391 |
| ... bound to an exact commit or item | 388 |
| Stops for a human decision | 249 |
| Median time from contract to done | 54 hours |
| ... first and third quartile | 1.4 hours, 16 days |

What the verifier caught in the 160 refused cards (keyword tags on the refusal receipts; one card can carry several):

| Defect | Cards |
| --- | ---: |
| Would break a production path: service, timer, deployment, activation, backup | 92 |
| Build or platform failure | 54 |
| Fail-open behaviour, or a missing guard | 37 |
| Security or privacy | 35 |
| Out of scope, or files missing from the commit | 9 |
| Built on a stale base | 8 |

In 40 of the 160 cards, the refusal also notes that the worker's own tests were green. That describes the situation, not the defect.

Who did the work: eleven worker configurations and five planner configurations, running models from the Grok, DeepSeek, Composer, Claude, Devin SWE, Kimi, Qwen and Gemini families, through Cursor, Devin, Hermes Agent and other harnesses. Codex and Claude Code took turns as orchestrator. The cards did not change when the models did.

## What it shows

**A worker's "finished" is a claim, not a result.** About one card in eleven that reached the verifier was refused at least once (160 of 1,757). By the approximate tags, most refusals were not cosmetic: 92 would have broken something running in production, 35 touched security or privacy.

**Green tests are not verification.** In 40 refused cards the receipt notes that the worker's own test suite passed. The defects were elsewhere: a scenario the tests did not cover, a real data set the fixtures did not resemble, a production path the tests never ran. A check that only reran the worker's tests would have passed them.

**A refusal is cheap when the state is on the card.** 131 of the 160 refused cards were fixed and closed. The refusal went back to the card with its evidence, and the next worker, often a different model, started from the card rather than from a conversation. That is what 283 of the 1,268 declared worker changes are.

**Grants stay exact.** 388 of 391 human grant lines name the exact commit or item they cover.

**Small work stays fast.** A quarter of the cards went from contract to done in under 1.4 hours. We did not measure why the long tail is long; in our reading, it is mostly work waiting on a human, a device or a release window.

**Long-term memory is the least measured part.** Only 39 cards record an explicit entry written to the project vault. The closing routine in [contract §6](contract.md#6-long-term-memory) was formalised late in the period; the next report will say whether it holds.

## How it was measured

1. A read-only snapshot of the board's database, deleted once the counts were taken.
2. Each role posts a receipt with a recognisable opening: the contract gate, the creation of a planner or worker task, the verifier's verdict, a declared change of worker, a grant line, a hold for human review. Counting those gives every line of the first table except refusals.
3. Refusals are not written in a fixed format, so they were found with a pattern match on the verifier's receipts (refused, rejected, NO-GO, failed, in French and English) and on the reasons given for a change of worker. Reading random samples of the matches, about nine in ten were real refusals; we did not keep the sample sizes, so treat this as a rough check. Because refusals also come from the reasons for a change of worker, a few of the 160 may come from cards without a counted verifier receipt. Refusals worded differently were missed, so the count can be off in both directions; read it as an order of magnitude.
4. Defect categories are keyword tags on the refusal receipts. They overlap and are approximate.
5. Cards from before September were migrated from the previous board with their comments; dates are those of the receipts.

The counting script is not published: it reads our receipt wording, which is free text. The [receipt format](contract.md#5-receipts) in this repository has a fixed `State:` line so that the same report can come from a simple parser. Making that parser part of the [`cartable` command](../cli/) is on the [roadmap](roadmap.md).

## Limits

- One operator, one board, real work. Not a controlled experiment: there is no group of cards that went without verification to compare against.
- Agents wrote most receipts. A receipt can be wrong; the verifier is asked to rerun the checks rather than trust it, which is the point of the contract.
- At least 97 cards were closed as done without a verifier receipt we could count (1,854 done, 1,757 verified). We did not break them down. The board did not enforce the rule mechanically; the [`cartable` command](../cli/) does.
- We cannot say how many refused defects would have been caught later, in review or in production.
- The comparison that controls for the harness, [one card, three harnesses](../demo/same-card-three-harnesses.md), has had two public runs. Every configuration passed on the [first card](../demo/2026-12-05/), and plain controls met the hidden acceptance on both [harder cards](../demo/2026-12-06/), so none of them could show a refusal. A check written after the second run found a gap the acceptance missed: four of six solutions would not start on a database that already held a duplicate.

The raw counts are in [field-report.json](field-report.json). If you run your own work through Cartable, publish your numbers the same way: counts only, method and limits beside them.
