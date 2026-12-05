# A small agent factory in T3 Code

[T3 Code](https://github.com/pingdotgg/t3code) is an open-source GUI that runs several coding agents side by side: Claude Code, Codex, OpenCode, Grok Build and others, each with your own subscription. It makes changing harness a click.

Cartable makes that click lossless. T3 Code gives you the agents; the card gives them one contract, so a thread can be closed, compacted or replaced without the work going with it. We run our own cards this way every day.

## Who does what

| Cartable role | In T3 Code | Rule |
| --- | --- | --- |
| Card | `cartable/cards/NNNN-*.md` in the repository, or a card on your board | The only source of truth. Threads are disposable; cards are not. |
| Orchestrator | Your main thread, on the model you usually work with | Writes the contract, routes the work, closes the card. Does not implement. |
| Planner | A second thread, on another provider, read-only | Its receipt is the plan of record. |
| Worker | A thread in its own worktree and branch | Implements inside the permissions, ends with a receipt. Never marks done. |
| Verifier | A new thread, on a different provider from the worker, with no access to the worker's conversation | Reruns the checks against the acceptance criteria. Can refuse. |
| Human | You | Grants with one line on the card (`GO merge <sha>`), not with "ok" in a chat. |
| Memory | Your notes vault, through an MCP server | Written when a significant card closes. |

Using different providers for worker and verifier is the cheapest independence you can buy: they are less likely to share blind spots. In our [field report](field-report.md), 40 refused cards had the worker's own tests passing.

## A card, end to end

```bash
pip install ./cli          # from a clone of this repository
cartable init              # in your project
cartable open --title "Rate limit login" --outcome "POST /login returns 429 on the sixth attempt from one client within a minute."
```

Fill in scope and acceptance in the new card, then in T3 Code:

1. **Orchestrator thread.** Load the [Cartable skill](../skill/cartable/SKILL.md) or the [`AGENTS.md` section](../adapters/AGENTS.md). Ask it to run card `0001`. It moves the card to `ready` and asks for a plan.
2. **Planner thread** (another provider). "Plan card 0001, read-only." It appends a planner receipt.
3. **Worker thread** (a worktree on its own branch). "Implement card 0001." Its brief is the card and the planner receipt, nothing else. It ends with `cartable receipt 0001 --role worker …` and the commit.
4. **Verifier thread** (a third provider, fresh). "Verify card 0001 against its acceptance; rerun every check." It appends `cartable receipt 0001 --role verifier --state verified=yes` (or `verified=failed`) with the evidence. A failure goes back to step 3, on the same card.
5. **You.** `cartable grant 0001 merge=<sha>` for the exact commit the verifier passed.
6. **Orchestrator.** Merges that commit, writes the memory line, and runs `cartable status 0001 done --as orchestrator`. The command refuses while there is no verifier receipt after the last worker receipt, or no memory line.

Stop at any step, close every thread, come back a week later with a different model: start from the card and its last receipt.

## Why it fits

- **T3 Code is where harnesses meet.** Without a shared contract, each one brings its own notion of "done". With one, they are interchangeable workers on the same card.
- **Worktrees isolate workers; cards isolate decisions.** The branch holds the code, the card holds why, who, and whether it was checked.
- **Nothing here depends on T3 Code.** The same card runs from a terminal, another GUI or a board. If T3 Code changes, nothing is lost.

Going further: when you have more cards than threads, add a [queue](hermes.md) that dispatches workers, and a [board](vikunja.md) where you only look at the Human Review column.
