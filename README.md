<div align="center">

<img src="docs/img/cartable.png" alt="Cartable — a French leather schoolbag with a red clasp" width="210">

# Cartable

**What your agents carry from one session to the next, whatever the harness.**

*French for **schoolbag** (`/kaʁ.tabl/`): your notebook, homework and rules travel in your bag — not inside one teacher's classroom.*

**Interoperable context you actually own:** a governed Obsidian Second Brain and a plain-Markdown work contract for AI agents, built on `AGENTS.md`, Agent Skills, and MCP — for solo builders and git teams alike.

<p>
  <a href="https://github.com/iamsupersocks/cartable/actions/workflows/ci.yml"><img src="https://github.com/iamsupersocks/cartable/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2ea043?style=flat-square" alt="License: MIT"></a>
  <a href="cli/pyproject.toml"><img src="https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square" alt="Python 3.10+"></a>
  <a href="docs/mcp.md"><img src="https://img.shields.io/badge/MCP-cartable--mcp-6d28d9?style=flat-square" alt="MCP: cartable-mcp"></a>
  <a href="cli/"><img src="https://img.shields.io/badge/Runtime_Deps-Zero-24292f?style=flat-square" alt="Zero runtime dependencies"></a>
  <a href="docs/field-report.md"><img src="https://img.shields.io/badge/Field_Report-2%2C288_cards-2563eb?style=flat-square" alt="2,288 cards measured"></a>
</p>

<p>
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/obsidian.md">Obsidian Second Brain</a> ·
  <a href="docs/mcp.md">MCP Server</a> ·
  <a href="docs/contract.md">Contract</a> ·
  <a href="#twenty-weeks-of-real-work">Field Report</a> ·
  <a href="#ecosystem--contributions-wanted">Ecosystem</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/architecture-light.svg">
  <img alt="Cartable architecture: interchangeable AI assistants and coding agents on top, the plain-Markdown Cartable contract in the middle (cards with Plan/Build/Verify/Human GO and optional board/queue, alongside a direct standalone vault path), and governed local memory in Obsidian at the bottom." src="docs/img/architecture-light.svg">
</picture>

<table>
<tr><td><b>Interoperable context, no walled garden</b></td><td>Built on open standards (<code>AGENTS.md</code>, Agent Skills, <a href="docs/mcp.md"><code>cartable-mcp</code></a>) and plain local Markdown — not a proprietary cloud database. Unlike vendor interoperability pledges that keep memories and internal state locked inside each app, your Second Brain, project decisions and in-flight work travel together.</td></tr>
<tr><td><b>Governed Second Brain (Obsidian)</b></td><td>Your notes, readings, methods and project decisions live in plain local Markdown — readable by any AI, written only through a human gate or fail-closed MCP. No vendor lock-in, no inbox mush, no memory poisoning. Works standalone without code (<a href="docs/obsidian.md">guide</a>).</td></tr>
<tr><td><b>Sits above every harness</b></td><td>Claude Code, Codex, Cursor, OpenCode, Grok Build, Hermes, T3 Code, local models: Cartable does not compete with your agents — it gives them one portable contract so you can stop one tool mid-task and resume with another.</td></tr>
<tr><td><b>Independent verification</b></td><td>The agent that wrote the change never approves it. A fresh verifier checks the real artifacts against acceptance criteria and can refuse — in our <a href="docs/field-report.md">20-week field report</a>, <b>1 card in 11 was refused</b>, including 40 whose worker tests were green.</td></tr>
<tr><td><b>Commit-bound human permissions</b></td><td><code>implement</code>, <code>push</code>, <code>merge</code>, <code>deploy</code> and <code>publish</code> are explicit grants, bound to an exact commit SHA. Grants stay human-only — never exposed to agents over MCP.</td></tr>
<tr><td><b>Solo or multi-human over plain git</b></td><td>Plain Markdown works for one person on a laptop and scales to teams over git: optional id prefixes (<code>a-0001</code>), <code>cartable claim</code>/<code>release</code> with git push as the referee, and <code>cartable/approvers.md</code> — no central server required.</td></tr>
</table>

> This repository was previously `planka-hermes-kanban`. The earlier material is kept in [`legacy/`](legacy/).

---

## Quick Start

### Path A — Obsidian Second Brain alone (no code, no board)

Want every AI assistant (Claude, ChatGPT, Codex, Cursor, local models) to share your Second Brain without vendor lock-in or auto-memory noise? Start straight at **Level 3**:

- **Want a ready-made Obsidian PKM vault?** Look at **[Margelle](https://margelle.net/)** (in French, by the creator of Optimike Obsidian MCP) and the free Obsidian + AI guides at **[Optimike](https://www.optimike.net/)**.
- **Want a 5-minute minimal DIY vault?** Follow [docs/obsidian.md](docs/obsidian.md) (`knowledge/`, `profile.md`, `methods/`, `projects/*.md`, read freely + approve every write).

### Path B — Multi-agent work in a code repository (CLI + MCP)

```bash
pip install ./cli          # installs `cartable` and `cartable-mcp` (Python 3.10+, zero deps)
cartable init              # creates cartable/cards/_template.md and cartable/memory/decisions.md
cartable open --title "Rate limit login" \
  --outcome "POST /login returns 429 on the sixth attempt from one client within a minute."
```

Add the eight rules from [`adapters/AGENTS.md`](adapters/AGENTS.md) to your repository's `AGENTS.md` (or use [`adapters/`](adapters/) for harnesses that read another file), and plug **`cartable-mcp`** into Claude Code, Codex, Cursor, T3 Code or Hermes:

```json
{
  "mcpServers": {
    "cartable": {
      "command": "cartable-mcp",
      "args": ["--root", "/path/to/your/project", "--allow-mutations"]
    }
  }
}
```

`cartable-mcp` is read-only without `--allow-mutations`, pins `--root`, supports `--allowed-roles worker|verifier`, and never exposes `cartable_grant` or `role="human"` to agents. Full reference: [docs/mcp.md](docs/mcp.md).

---

## Why

Claude Code, Codex, Cursor, Devin, an open-weight model in a loop: every agent harness competes on what happens *inside* a session. None of them owns what happens *between* sessions and *between* agents:

- the state of the work lives in a conversation that gets compacted, closed or replaced;
- the agent that wrote the change is often the one asked whether it works;
- "done" means the model stopped talking, not that someone checked the result;
- a permission given once is either forgotten or quietly stretched to cover the next action;
- personal and project memory stays trapped in one vendor's app, or fills up silently with noisy guesses scraped from unread mail and raw chats.

Cartable is the layer that sits outside the harness and fixes those five things. It is a **contract first**. Tools come second, and every tool is optional.

The test is simple: stop an agent halfway through a task and give the task to a different harness. If the new one can resume from what is written down, without the old conversation, you have a cartable. If it can't, the state of your project lives in a chat window. The longer argument is in [MANIFESTO.md](MANIFESTO.md).

### Why a governed Markdown Second Brain instead of auto-memory

No AI vendor wants to be interchangeable, so built-in memory locks you in. Worse, an assistant that enriches its own black-box memory from unread emails, web pages or raw chats creates two problems at once: **context mush** (caricatured profiles and unrelated projects mixed together) and **memory poisoning** (untrusted external content planting persistent instructions into future sessions).

A local Markdown vault (such as Obsidian) works first as a real **human Second Brain** — your notes, readings, research, methods and project history, inspectable and linked by you — that any AI tool can read on demand. Cartable keeps three layers strictly separate so heavy AI usage never floods your Second Brain:

1. **Second Brain & personal vault** (knowledge, readings, methods, working rules) — curated, human-first, slow-moving.
2. **Per-project memory** (one note per project or `decisions.md`) — intent, dated decisions with their reason, risks and next action.
3. **Live execution cards** (`cartable/cards/*.md`) — short-lived work moving across tools and agents, never dumped wholesale into your vault.

Agents read freely, write rarely, and never silently rewrite your Second Brain from untrusted inputs.

---

## Twenty weeks of real work

We run our own work this way. From July to December 2026, one person's board went through 2,288 cards across 27 products and projects, with eleven worker configurations and five planner configurations from eight model families.

![Field report: 2,288 contracts, 160 cards refused by the verifier, and what it caught](docs/img/field-report.svg)

- **1 card in 11 that reached the verifier was refused at least once** (160 of 1,757). By approximate keyword tags, 92 of those would have broken a production path and 35 touched security or privacy.
- **40 were refused while the worker's own tests were green.** A check that only reran those tests would have passed them.
- **131 of the 160 were fixed and closed**, often by a different model, starting from the card rather than from a conversation.
- **388 of 391 human grants** name the exact commit or item they cover.

Method, limits and raw counts: [docs/field-report.md](docs/field-report.md). Counts only; no titles, projects or text left the board.

---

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

---

## Four levels, one contract

You don't need a server to start, and the levels are not a staircase you must climb in order. Each level adds one capability and can be replaced by an equivalent tool — or used on its own (for example, starting directly at **Level 3** for a governed Obsidian Second Brain without a board or a worker queue).

| Level | Adds | What we use | Swap for |
| --- | --- | --- | --- |
| 0. Files | Cards and receipts in the repository | Markdown in [`cartable/`](cartable/) + [`cartable-mcp`](docs/mcp.md) | Any folder versioned with the code |
| 1. Board | A shared view for humans | Vikunja (self-hosted) | Any board with an API |
| 2. Queue | Execution order, dependencies, isolated workers | The Kanban of [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Any task queue agents can claim from |
| 3. Memory | Human-first Second Brain, project decisions and history | Obsidian, through [Optimike Obsidian MCP](https://github.com/optimikelabs/optimike-obsidian-mcp) | Any local Markdown or notes system with governed writes |

Details, costs and when to move up a level: [docs/levels.md](docs/levels.md). How we run each level in practice:

- [MCP server (`cartable-mcp`)](docs/mcp.md): zero-dependency stdio server for Claude Code, Codex, Cursor, T3 Code and Hermes.
- [Vikunja board](docs/vikunja.md): layout, agent account, grants an agent can match.
- [Queue with planner and isolated workers](docs/hermes.md), with an [example worker configuration](examples/workers.example.yaml).
- [Obsidian Second Brain & memory](docs/obsidian.md): starting with a portable vault alone (Margelle / Optimike or 5-minute DIY), keeping the three layers separate, bridging repositories to project notes, and governing agent writes against noise and memory poisoning.

Two more pieces apply at every level:

- [Agent Skill](skill/cartable/SKILL.md): the procedure as a portable skill, for harnesses that load skills.
- [Instruction guard](docs/instruction-guard.md): in a shared repository, check who changed `AGENTS.md`, `CLAUDE.md` and similar files before your agents obey them.

---

## Ecosystem & contributions wanted

Cartable is meant to be neutral infrastructure shared across harnesses, boards and note systems. Every empty slot below is a small, self-contained PR — see [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/roadmap.md](docs/roadmap.md).

| Surface | Ready | Open for contributions |
| --- | --- | --- |
| **Harnesses** | [`AGENTS.md`](adapters/AGENTS.md), [`CLAUDE.md`](adapters/CLAUDE.md), [Cursor](adapters/cursor/cartable.mdc), [T3 Code](docs/t3-code.md), [Agent Skill](skill/cartable/SKILL.md) | [Gemini CLI (#7)](https://github.com/iamsupersocks/cartable/issues/7), [Windsurf / Cline / Aider / Zed / OpenCode (#8)](https://github.com/iamsupersocks/cartable/issues/8) |
| **CLI, MCP & CI** | [`cartable` CLI](cli/), [`cartable-mcp`](docs/mcp.md), [`instruction_guard.py`](docs/instruction-guard.md) | [GitHub Action for `cartable check` (#9)](https://github.com/iamsupersocks/cartable/issues/9), [`cartable stats` (#10)](https://github.com/iamsupersocks/cartable/issues/10) |
| **Level 1 · Boards** | [Vikunja guide](docs/vikunja.md) | [GitHub Projects (#11)](https://github.com/iamsupersocks/cartable/issues/11), Linear, Plane, Kanboard, Kairélys |
| **Level 2 · Queues** | [Hermes Kanban guide](docs/hermes.md) | Any queue with dependencies and isolated worktrees |
| **Level 3 · Second Brain** | [Obsidian + Optimike Obsidian MCP](docs/obsidian.md), [Margelle PKM](https://margelle.net/) | Other local-first note systems with governed writes |
| **Field data & demos** | [20-week field report](docs/field-report.md), [Demo 1](demo/2026-12-05/), [Demo 2](demo/2026-12-06/), [Replay protocol](demo/replay-refused-cards.md) | [Share your field report (#12)](https://github.com/iamsupersocks/cartable/issues/12), real refused cards |

We run this repository with its own contract: every non-trivial PR carries a card or receipt and passes `pytest -q tests`, `cli` tests and `cartable check` in CI.

---

## Isn't this a lot of ceremony?

More than "ask the agent and merge". Here is what it costs and what it bought us.

**The cost.** A card is about ten lines, written once. A verifier is one more agent pass, on another provider when you can. A grant is one line. Trivial changes skip the card entirely: one file, nothing beyond the request, easy to revert, obvious check (see the [skill](skill/cartable/SKILL.md)). The [`cartable` CLI](cli/), [`cartable-mcp`](docs/mcp.md) and the queue write the receipts, so nobody types them by hand.

**What it bought.** One card in eleven that reached the verifier was refused, and most refusals were the expensive kind: production, security, a missing guard. A quarter of the cards still went from contract to done in under 1.4 hours.

The ceremony is the part that lets you change model, harness or machine on Monday without losing Friday's work. If it doesn't pay for itself on your project, stay at level 0, use the Obsidian vault alone, or don't use it.

## Run it in T3 Code

[T3 Code](https://github.com/pingdotgg/t3code) runs Claude Code, Codex, OpenCode, Grok Build and other agents side by side in one window. Cartable gives them one contract: orchestrator in your main thread, planner and verifier on other providers, workers in their own worktrees, and the card as the only state. [docs/t3-code.md](docs/t3-code.md) walks one card through it end to end.

Nothing here depends on T3 Code. The same card runs from a terminal, another GUI or a board.

## Status

The contract and levels 1 to 3 run one person's daily work across several harnesses and models; the [field report](docs/field-report.md) gives the numbers. This repository is the portable version of that setup. The first run of the controlled comparison, [one card, three harnesses](demo/2026-12-05/), is published: a worker stopped on one harness and a different model on another harness finished from the card alone. On that easy card every configuration passed, controls included. A [second run](demo/2026-12-06/) tried two harder cards on plain controls first, a worker with no card and no verifier: all six runs met every hidden check, so the full matrix was not run. On these two closed, well-specified tasks, today's models met the hidden acceptance without the contract, though four of the six solutions would not start on a database that already held a duplicate, which the acceptance did not test. The verification claim rests on the field report until real refused cards are replayed.

## What Cartable is not

- Not a new harness, agent framework or SaaS.
- Not a replacement for issues and pull requests. A card can point to them; it holds the contract and the receipts around them.
- Not a model router. Which model does the work is a decision recorded on the card, not made by Cartable.

## Related projects

- [Margelle](https://margelle.net/): a ready-made Obsidian PKM vault and guided method built on the same portable-notes principle (keep your notes in plain Markdown, switch AI without starting over, approve before writing; in French), alongside free Obsidian + AI guides at [Optimike](https://www.optimike.net/).
- [Optimike Obsidian MCP](https://github.com/optimikelabs/optimike-obsidian-mcp): governed read and write access to an Obsidian vault, used here for level 3.
- [Kairélys](https://github.com/optimikelabs/kairelys): task management for humans and agents inside Obsidian. A possible level 1–2 backend for people who want everything in the vault.

## License

MIT. See [LICENSE](LICENSE).
