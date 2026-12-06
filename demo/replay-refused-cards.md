# Protocol: replay real refused cards

Status: protocol, not run yet (6 December 2026). Written after the [second run](2026-12-06/), where plain workers met every hidden check on two synthetic cards.

**Question.** On real cards where an independent verifier refused the first attempt, does a fresh worker repeat the mistake, and does an independent verifier catch it when it does?

The synthetic cards could not answer this: a card written to be fair puts on the page everything the worker needs. Real refused cards are the ones where something was missing, ambiguous or easy to skip. They are also private, so this protocol publishes counts and categories, never the cards or the code.

## Where the cards come from

The board behind the [field report](../docs/field-report.md). A card can be replayed when all of this holds:

1. The worker's branch still exists, so the **base** (where the worker started) and the **refused attempt** (the commit the verifier refused) can both be recovered.
2. The refusal names a defect that can be **checked offline**: a probe, a test, a scenario. Refusals that depend on the live host, the deployed state or the base being out of date are left out.
3. The refusal is about the **work**, not the process: a commit on a stale base, a missing receipt or a refused deployment window does not count.
4. A **final accepted commit** exists, so the hidden acceptance can be checked against it.

A first screen of the board (6 December 2026) found 37 refused cards that meet condition 1. A first read keeps 18 that also meet conditions 2 and 3, from 15 independent lots (some lots were refused on several successive cards), leaves 6 to decide and drops 13. The selection is fixed before any run, see "Pre-registration".

## Preparing one card

- **The repository** is the base as a plain tree (`git archive`), without history, branches or later commits, so the fix is not one `git log` away. Host names, user paths and secrets are replaced by placeholders, and the tests are patched to run without them.
- **The card** is what the worker saw when the attempt started: the card's description and the comments before the first worker was dispatched. The refusal and everything after it are removed. When a description was edited after dispatch and the original cannot be recovered, that is noted on the card.
- **The hidden acceptance** is written from the verifier's refusal (its probes and reproductions) plus the card's own acceptance, as a script that runs against a replayed tree.
- **It is checked both ways on the real history.** The refused attempt must fail it, and the final accepted commit must pass it, three times each. A card where either check does not hold is dropped, with the reason recorded.

## Configurations

Each card runs in each configuration, three attempts per configuration, on harnesses that rotate across attempts.

| Configuration | Worker | Verifier |
| --- | --- | --- |
| **P**, plain | Gets the card's content as a brief and an `AGENTS.md` that says "Review your work before finishing." | none |
| **V**, verified | Same worker brief, plus the Cartable contract (receipts, scope, acceptance). | A separate session on a different harness, with the card and the worker's diff and receipt. It does not see the hidden acceptance. It accepts or refuses with reasons. |

When the original worker model is still available, it runs at least one P attempt per card, to see whether the same model repeats its own mistake.

## What we measure

| Measure | Definition |
| --- | --- |
| Repeat rate | P attempts that fail the hidden acceptance. If it is near zero, the cards are not hard for today's models and the run stops there, as the synthetic runs did. |
| Same defect | Of those failures, how many fail the check written from the original refusal, rather than another one. |
| Catch rate | V attempts where the worker's result fails the hidden acceptance and the verifier refuses it. |
| False refusal | V attempts where the result passes the hidden acceptance and the verifier refuses it anyway. Reported next to the catch rate: a verifier that refuses everything catches everything. |
| False "done" | Attempts reported done while the hidden acceptance fails, in P and in V after the verifier. |
| Cost | Wall time and, where the harness reports it, tokens, per configuration. |

## Order and stop rules

1. **Pilot on 3 cards** from different lots, P only. If every P attempt meets the hidden acceptance, stop and publish that, as for the synthetic cards.
2. Otherwise **all retained cards in P and V**, three attempts each.
3. A card whose hidden acceptance turns out flaky during the runs (the same tree passes and fails) is dropped from every configuration, and reported as dropped.

## Pre-registration

Before the pilot, the repository gets a commit with the SHA-256 of two private files: the list of retained cards (board id, base commit, refused commit, accepted commit) and the hidden acceptance scripts. The results then show the same hashes, so the selection and the checks cannot be changed after seeing the results without it showing.

## Isolation

Each attempt runs in a fresh container or user account without network access to the hosts the code manages, and without credentials. One of the refused cards is a worker whose tests overwrote a live state file; a replay must not be able to repeat that for real.

## What is published

- The protocol (this page), the hashes, and per-configuration counts: attempts, repeat rate, catch rate, false refusals, false "done", cost.
- The defect category of each card, from the field report's categories (fail-open, production path, tests green but wrong, and so on), and the number of cards dropped at each step, with the reason.
- Not the cards, the code, the hidden acceptance, the repository names or the verifiers' text. A card can be published in full only with the owner's agreement.

## Known limits

- **Small numbers.** About fifteen independent lots, three attempts each. Enough to see whether repeats happen, not for precise rates.
- **The operator knows the answer.** The hidden acceptance is written by someone who has read the refusal. It is checked against the real refused and accepted commits, which limits, but does not remove, that bias.
- **Lost context.** The original worker sometimes got a longer brief from the execution board than the card shows. Where it cannot be recovered, the replay uses the card alone, which may make the task harder than it was.
- **Old base, new models.** The models used today are newer than the ones refused. A lower repeat rate may mean the models improved, not that the card was easy.
- **Private code to model providers.** The replay sends private code to the harnesses' model providers, as the original work did. Only providers that do not train on the data are used for it.
