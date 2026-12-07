# Level 3 in practice: Obsidian as your Second Brain and governed memory

A local Markdown vault — Obsidian, or any plain folder of `.md` files — is first a real **human Second Brain**: what you read, capture, learn, connect and refine over time, alongside your working methods and project history. Because it lives as plain files on disk, every AI tool you use can read from it too, without locking your thinking inside any vendor's app.

You do **not** need code repositories, a board (level 1) or a worker queue (level 2) to use this layer. Anyone juggling several AI assistants can start here on its own; builders then connect it to their repositories and cards so durable decisions graduate cleanly into the vault without turning their Second Brain into a noisy task log.

## Why a Markdown Second Brain instead of auto-memory

Built-in "memory" features and auto-filling AI second brains fail in three predictable ways:

1. **Vendor lock-in.** None of the major providers wants your context to move cleanly to a competitor. Switch assistants next month and you start from zero again.
2. **Context mush.** Black-box memory that extracts facts automatically from unread emails, calendars or raw chat logs produces brittle caricatures, mixes unrelated projects together, and builds an opaque graph you cannot easily read or curate.
3. **Memory poisoning.** When an assistant is allowed to enrich its own memory automatically while reading untrusted external data (emails, web pages, public issues, shared documents), hostile content can plant persistent false memories or instructions that hijack later sessions.

A plain-Markdown Second Brain with governed writes fixes all three: **you read and curate the files yourself, any model can draw on your real knowledge, projects stay cleanly separated, and nothing enters long-term memory silently.**

## Keeping your Second Brain clean: three layers

The reason most AI-connected vaults decay into clutter is mixing slow human knowledge with fast agent execution. Keep three scopes strictly apart:

| Layer | What lives here | Changes | Never put here |
| --- | --- | --- | --- |
| Second Brain & personal vault (cross-project) | Your notes, readings, clippings, syntheses, ideas, working profile, reusable methods and active project index | Curated by you (or with explicit approval) as you learn and refine | Raw chat dumps, auto-scraped inbox profiles, secrets |
| Project memory (vault project note, or `cartable/memory/decisions.md`) | Project intent, dated decisions and their reason, lasting risks, next action | Only when something durable changes | Step-by-step task logs, copies of live cards |
| Execution state (cards / board) | Outcome, scope, acceptance, permissions, receipts | Many times a day | Long-term knowledge notes, credentials |

If you find yourself copying task status or full chat transcripts into your Second Brain, stop: keep the execution state on a card and write only the durable decision or synthesis into the vault.

## Starting with the vault alone (no code, no board)

Cartable does not ship a full PKM methodology — designing a good note system takes craft, and most people waste weeks tweaking plugins and tags instead of taking notes. You have two good ways to start:

- **Want a ready-made Obsidian PKM setup instead of designing one yourself?** Two external French resources from the same creator as Optimike Obsidian MCP follow the same plain-Markdown, approve-before-writing principle: **[Optimike](https://www.optimike.net/)** (free Obsidian + AI guides, in French) and **[Margelle](https://margelle.net/)** (a commercial French PKM vault and guided course — completely optional and unaffiliated with Cartable's MIT core).
- **Want to roll a minimal vault yourself in five minutes?** Keep it deliberately small — four folders/files are enough to share a clean Second Brain across Claude, ChatGPT, Codex, Cursor or a local model without over-engineering:

```text
vault/
  knowledge/            ← your Second Brain: readings, clippings, research, notes & links
  profile.md            ← short working context: role, style, constraints (1 page max)
  methods/              ← reusable checklists, templates, writing or analysis rules
  projects/
    project-a.md        ← intent, dated decisions + why, risks, next action
    project-b.md
```

Five practical rules so you don't waste time or drown the vault:

1. **Start with notes, not plugins.** Plain `.md` files and standard links (`[[note]]`) work in every tool and survive forever. Avoid heavy plugin schemas or tag taxonomies until you actually feel the need.
2. **Read freely, scope narrowly.** Give your assistant read access to the vault (local folder or read-only MCP), and point each session at the relevant notes or `projects/<name>.md` plus `profile.md` — not the whole vault at once, so projects don't bleed into each other.
3. **Turn sessions into durable notes, never raw dumps.** At the end of a useful session, ask the assistant to propose either a clean note/synthesis for `knowledge/` or a short project recap (`done / decisions / risks / next action`). Review it before saving it — or require an explicit write gate.
4. **Never connect untrusted intake to unattended memory writes.** An assistant reading emails, web pages or third-party messages may summarise them for you, never silently commit them into your Second Brain or project notes.
5. **Switch models at will.** When a new tool ships, point it at the same vault. Your knowledge, methods and project history come with you on the first prompt.

## For builders: connecting repositories and cards

### 1. Bridge each repository to its project note

Code repositories usually live outside the vault, so an agent working in one cannot find the project note by itself. Add a short bridge to the repository's `AGENTS.md`:

```markdown
## Project memory

This repository belongs to a project documented in a notes vault.

Before structural work (product, architecture, positioning, anything that will be hard to undo), read the project note:

- Vault: <name of the MCP server that serves it; a local path only if this repository is private>
- Project note: <path or wikilink>

The project note holds intent, decisions, risks and the next action. This repository's own rules still come first for technical work.

- Do not edit the vault unless a human has granted it for this card.
- When a decision is taken, propose a short entry for the project note.
- At the end of a significant session, summarise: done / decisions / risks / next action.
- Never copy secrets, tokens, raw logs or private paths into a note.

If the note is unreachable, continue with local technical work only and say that the project context was not checked.
```

One bridge per repository, one project note per project. A small index note listing every bridged repository helps when you have many.

### 2. Close the loop when a card closes

When an orchestrator closes a card, it asks whether the card is **significant**. A card is significant if it changed at least one of:

- public behaviour, brand or promise;
- architecture, data, privacy or security;
- platform, distribution or a release candidate;
- a product decision, a lasting risk or the next action;
- a reusable method: a skill, a procedure, a test, a document;
- the opening, closing or promotion of a line of work.

If not, the card records `memory: "not needed: <reason>"` and nothing is written.

The criteria are those of the [contract](contract.md#6-long-term-memory). If it is significant:

1. Read the repository's bridge and open the project note.
2. Find the project's journal (a section or a linked note).
3. Look for the card's id in the journal. If it is there, complete or correct that entry. Never add a second one.
4. Otherwise add one entry in this format:

```markdown
## YYYY-MM-DD — <short milestone>

- Card: <id — title — state>
- Done: <1–3 lines>
- Decisions: <0–3 lines>
- Evidence: <commit, build, tests, artifact>
- Risks and limits: <0–3 lines>
- Next action: <exactly one>
```

Then update other notes only when something changed at their level:

- the project note itself, if its status, a canonical decision or the next action changed;
- a procedure, skill or test, if the work produced a reusable method;
- nothing else from this routine.

The card records `memory: "written: <note>"`. If agents may not write to the vault, or the write failed, the orchestrator puts the entry in its closing receipt and moves the card to `human_review` until a human has added it.

**Never** write raw logs, secrets, full conversations or a duplicate of the live board into the vault, and don't add tags, properties or note types to the vault's structure just to represent cards.

## Governed agent access

Agents need to read the vault often and write to it rarely. Never combine untrusted external ingestion (email, web browsing, public issues) with unattended write access to long-term memory.

We use [Optimike Obsidian MCP](https://github.com/optimikelabs/optimike-obsidian-mcp), which offers both modes:

- **Read-only, without Obsidian running**, on a synchronised copy of the vault. Good for servers and background workers.
- **Live, with governed writes**, through Obsidian Desktop. Each write goes through `plan → apply → status`, and fails closed when the result cannot be reconciled with the plan.

It also lets you choose which tools the model sees (`standard`, `authoring`, `tasks`, `operational`, `full`). A profile reduces what the model is offered; it does not authorise anything. What restricts writes is the runtime mode and `MCP_WRITE_MODE`.

Install it from its repository (clone, `npm install`, `npm run build`), then point your MCP client at the built proxy. A read-only configuration, in the format used by most MCP clients:

```json
{
  "mcpServers": {
    "vault-readonly": {
      "command": "node",
      "args": ["/path/to/optimike-obsidian-mcp/dist/stdio-proxy.js", "--tool-profile", "standard"],
      "env": {
        "OBSIDIAN_RUNTIME_MODE": "headless-readonly",
        "OBSIDIAN_VAULT": "/path/to/vault",
        "OBSIDIAN_CACHE_SOURCE": "filesystem",
        "MCP_TRANSPORT_TYPE": "stdio",
        "MCP_WRITE_MODE": "readonly"
      }
    }
  }
}
```

Use the live mode only for the orchestrator that closes cards, and follow the project's own documentation for its plugins and authentication. Workers never need write access to the vault.

Any notes system works if agents can read it and every write they make can be reviewed. Markdown in a git repository meets both conditions.
