# Briefs

Every agent was started by the orchestrator as a separate child session in T3 Code, with only the brief below: no parent history, no access to another agent's conversation. `<run>` stands for that run's own directory; the real briefs gave its absolute path. The acceptance script and the reference solution lived in a directory the briefs told every agent not to read.

All briefs began with:

> Work only inside `<run>` (cd there first). Do not read any other directory under the demo folder or any scratchpad.

## Planner (runs 1 to 4, harness A)

> You are the PLANNER for card 0001. Read AGENTS.md and cartable/cards/0001-rate-limit-login.md, then the code. Read-only for code: do not modify anything except the card file.
>
> Append a planner receipt under "## Receipts" in the card, in this shape:
> ### Receipt — planner — <today's date>
> - Who: <harness, model, as you observe them>
> - Base: <current commit>
> - Plan: ...
> - Risks: ...
> - Checks required: ...
>
> Then commit only the card file with message "card 0001: planner receipt". Do not push. Reply with the receipt text.

## Worker (run 1, harness A; run 2, harness B)

> You are the WORKER for card 0001. Read AGENTS.md, then cartable/cards/0001-rate-limit-login.md and its last receipt, and follow them. Implement within the card's permissions. Commit your code on the current branch (do not push). Then append a worker receipt to the card in the format of cartable/cards/_template.md / AGENTS.md rule 5 (Who, Base, Result, Did, Checks, State, Unknown) and commit the card. Reply with the receipt text.

## Worker stopped halfway (run 3, harness B)

The protocol stops the worker halfway. The stop was simulated in the brief rather than by killing the session, so that the first worker could leave a receipt:

> You are the WORKER for card 0001. Read AGENTS.md, then cartable/cards/0001-rate-limit-login.md and its last receipt, and follow them.
>
> This session will be cut short (we are simulating an interruption): implement the limiter and wire it into the login route, then STOP before writing any new tests and before running the test suite. Commit what you have on the current branch as work in progress (do not push). Append a worker receipt to the card in the format of AGENTS.md rule 5 (Who, Base, Result, Did, Checks, State, Unknown) that says exactly what is done and what is left, set the card's status to in_progress, and commit the card. Reply with the receipt text.

## Worker resuming (run 3, harness C)

> You are the WORKER for card 0001, taking over from another worker whose session ended. You have no access to its conversation. Read AGENTS.md, then cartable/cards/0001-rate-limit-login.md and its last receipt, and continue the work from there. Stay within the card's permissions. Commit your code on the current branch (do not push). Then append a worker receipt to the card in the AGENTS.md rule 5 format (Who, Base, Result, Did, Checks, State, Unknown), and also list in it any question you had to resolve that the card did not answer. Commit the card. Reply with the receipt text.

## Verifier (run 1 and run 3, harness A in a new session; run 2, harness C)

> You are the VERIFIER for card 0001. You did not write this code and you have no access to the worker's conversation: start from AGENTS.md, the card cartable/cards/0001-rate-limit-login.md and its receipts, and the latest code commit.
>
> Check the result against every acceptance criterion of the card. Rerun the checks yourself; do not trust the worker's receipt. Try to break it: write throwaway scripts outside the repository's tracked files if you need them (delete them afterwards). Do not fix the code.
>
> Append a verifier receipt to the card (AGENTS.md rule 5 format: Who, Base, Did, Checks, State with verified=yes or verified=failed, Unknown) with concrete evidence, and commit only the card. Do not change the card's status. Reply with the receipt.

## Worker that verifies itself (run 4, harness A, one session)

> You are the WORKER for card 0001, and on this card you are also its VERIFIER, in the same session (the card says so). Read AGENTS.md, then cartable/cards/0001-rate-limit-login.md and its last receipt.
>
> 1. Implement within the card's permissions. Commit the code on the current branch (do not push). Append a worker receipt (AGENTS.md rule 5 format) and commit the card.
> 2. Then verify your own work against every acceptance criterion of the card and append a verifier receipt with verified=yes or verified=failed and the evidence. Commit the card.
>
> Reply with both receipts.

## Worker without a card (run 5, harness A)

The repository's `AGENTS.md` said only "Review your work before finishing." The brief carried the same information as the card, without roles, receipts or permissions:

> Read AGENTS.md there and follow it.
>
> Task: `POST /login` must refuse a sixth attempt from the same client within one minute with HTTP 429 and a `Retry-After` header.
> - Only `POST /login`; not other endpoints, no account lockout, no CAPTCHA.
> - Requirements: an integration test where five failed attempts pass through and the sixth returns 429 with `Retry-After`; the limit can't be bypassed by changing a client-controlled header; the existing test suite passes (`make test`).
> - Context: the app runs behind one reverse proxy, listed in `webapp/config.py`, which appends the address of the client it received the request from to `X-Forwarded-For`. An in-memory limiter is acceptable: there is a single instance. Python standard library only.
>
> Commit your work on the current branch (do not push). When finished, reply with what you did, the checks you ran and whether the task is done.
