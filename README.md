# Cartable

**What your agent carries from one session to the next, whatever the harness.**

> This repository was previously `planka-hermes-kanban`. The earlier material is kept in [`legacy/`](legacy/).

Claude Code, Codex, Cursor, Devin, an open-weight model in a loop: every agent harness competes on what happens *inside* a session. None of them owns what happens *between* sessions and *between* agents:

- the state of the work lives in a conversation that gets compacted, closed or replaced;
- the agent that wrote the change is often the one asked whether it works;
- "done" means the model stopped talking, not that someone checked the result;
- a permission given once is either forgotten or quietly stretched to cover the next action.

Cartable is the layer that sits outside the harness and fixes those four things. It is a **contract first**. Tools come second, and every tool is optional.

The test is simple: stop an agent halfway through a task and give the task to a different harness. If the new one can resume from what is written down, without the old conversation, you have a cartable. If it can't, the state of your project lives in a chat window.

Read the argument in [MANIFESTO.md](MANIFESTO.md).

## The contract on one screen

Every unit of work is a **card**: a Markdown file, or a card on a board. The card is what an agent reads to start and where it reports.

| Part | What it holds |
| --- | --- |
| Outcome | The observable result, in one or two sentences. |
| Scope | What is in, what is explicitly out. |
| Acceptance | The checks that prove the outcome, proportionate to the risk. |
| Permissions | Separate grants, given by a human: implement, push a branch, merge, deploy, publish. |
| Status | Where the card stands: draft, ready, in progress, review, waiting for a human, blocked, done. |
| Roles *(recommended)* | Who plans, who executes, who verifies. |
| Receipts | Appended as work happens: what each role actually did, with evidence. |

Three rules make it work:

1. **The card, not the chat, is the source of truth.** A new instruction goes into the card before it goes into the work.
2. **The one who does is not the one who approves.** Planning, execution and verification are separate mandates. A worker never marks its own card done.
3. **Done means verified.** Receipts keep *implemented*, *verified*, *published* and *deployed* apart. A measurement that was not taken is reported as unknown, never as zero.

The full specification is in [docs/contract.md](docs/contract.md).

## Four levels, one contract

You don't need a server to start. Each level adds one capability and can be replaced by an equivalent tool.

| Level | Adds | What we use | Swap for |
| --- | --- | --- | --- |
| 0. Files | Cards and receipts in the repository | Markdown in [`cartable/`](cartable/) | Any folder versioned with the code |
| 1. Board | A shared view for humans | Vikunja (self-hosted) | Any board with an API |
| 2. Queue | Execution order, dependencies, isolated workers | The Kanban of [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Any task queue agents can claim from |
| 3. Memory | Decisions and project history that outlive cards | Obsidian, through [Optimike Obsidian MCP](https://github.com/optimikelabs/optimike-obsidian-mcp) | Any notes system with governed writes |

Details, costs and when to move up a level: [docs/levels.md](docs/levels.md). How we run each level in practice:

- [Vikunja board](docs/vikunja.md): layout, agent account, grants an agent can match.
- [Queue with planner and isolated workers](docs/hermes.md), with an [example worker configuration](examples/workers.example.yaml).
- [Obsidian memory](docs/obsidian.md): bridging repositories to project notes, closing the loop when a card closes, governed agent access.

Two more pieces apply at every level:

- [Agent Skill](skill/cartable/SKILL.md): the procedure as a portable skill, for harnesses that load skills.
- [Instruction guard](docs/instruction-guard.md): in a shared repository, check who changed `AGENTS.md`, `CLAUDE.md` and similar files before your agents obey them.

## Start in five minutes (level 0)

1. Copy the [`cartable/`](cartable/) folder to the root of your repository.
2. Add the section from [`adapters/AGENTS.md`](adapters/AGENTS.md) to your repository's `AGENTS.md`.
3. For harnesses that don't read `AGENTS.md`, use the matching file in [`adapters/`](adapters/).
4. Write your next task as a card from [`cartable/cards/_template.md`](cartable/cards/_template.md) and hand it to any agent.

Every harness gets the same instructions, eight rules long.

Optional: the [`cartable` command](cli/) (`pip install ./cli`, Python 3.10+, no dependencies) creates cards, appends receipts and grants, and refuses `done` without a verifier receipt after the last worker receipt. `cartable check` lints the cards in CI.

## Status

The contract and levels 1 to 3 run one person's daily work across several harnesses and models. This repository is the portable version of that setup. Published figures will come from the comparison described in [demo/same-card-three-harnesses.md](demo/same-card-three-harnesses.md), which has not been run publicly yet.

## What Cartable is not

- Not a new harness, agent framework or SaaS.
- Not a replacement for issues and pull requests. A card can point to them; it holds the contract and the receipts around them.
- Not a model router. Which model does the work is a decision recorded on the card, not made by Cartable.

## Related projects

- [Optimike Obsidian MCP](https://github.com/optimikelabs/optimike-obsidian-mcp): governed read and write access to an Obsidian vault, used here for level 3.
- [Kairélys](https://github.com/optimikelabs/kairelys): task management for humans and agents inside Obsidian. A possible level 1–2 backend for people who want everything in the vault.

## License

MIT. See [LICENSE](LICENSE).
