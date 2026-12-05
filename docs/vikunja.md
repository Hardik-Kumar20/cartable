# Level 1 in practice: a Vikunja board

[Vikunja](https://vikunja.io) is a self-hosted task manager with Kanban views and an HTTP API. Any board with an API can play this role; this page describes the conventions that make one work with agents.

## Layout

- **One project per product or repository.** A personal "inbox" project for everything else.
- **One Kanban column per state** of the [contract](contract.md#2-states): Draft, Ready, In Progress, Review, Human Review, Blocked, Done.
- **The card description is the contract:** outcome, scope, acceptance, permissions, roles, budget. Keep it readable by a human first.
- **Comments are receipts.** One comment per receipt, in the [receipt format](contract.md#5-receipts), so the history of a card reads top to bottom. Each role posts its own receipt; with a queue (level 2), workers report to the queue and the orchestrator copies their receipts to the card.
- **Labels** for what cuts across projects (for example `security`, `release`), not for states.

## Agents on the board

- Agents use a **dedicated account** with access only to the projects they work on. Its token lives in the agent host's secret store, never in a prompt or a card.
- Agents reach the board through **one bounded command or MCP server** that exposes only what they need: open a card, read a card, add a receipt, move a card. No raw API access from a model.
- The board is not the agents' work queue. Workers are dispatched from the queue (level 2).
- The tool agents use never edits the permissions written in a card's description. Agents with write access to the project could still do it through the API, so a permission counts only when a human confirms it with a grant comment (below).

## Grants that agents can match

A permission typed in chat is ambiguous. On the board, we use a fixed line that a human posts as a comment from their own account, with the full commit hash:

```text
GO merge 8c41d07e5b2f9a14c3d6e7f8091a2b3c4d5e6f70
GO deploy 8c41d07e5b2f9a14c3d6e7f8091a2b3c4d5e6f70
GO publish <what, exactly: release tag, post, page>
```

The orchestrator looks for that exact line, posted by a human account, naming exactly the commit or the item it is about to act on. A different commit, a paraphrase or a line posted by the agent account does not count. Vikunja has no built-in notion of this: it is a convention enforced by the tool that agents use to read the board.

## When something is waiting for you

Move the card to **Human Review** and write the question in a comment, phrased so it can be answered in one line. A board filtered on that column is your to-do list.
