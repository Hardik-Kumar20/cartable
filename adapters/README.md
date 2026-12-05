# Harness adapters

The rules are written once, in [`AGENTS.md`](AGENTS.md). Each harness only needs to be told to load them.

| Harness | What to do |
| --- | --- |
| Codex, Cursor, and other tools that read `AGENTS.md` | Paste the section into the repository's `AGENTS.md`. |
| Claude Code | Paste it into `AGENTS.md`, then add [`CLAUDE.md`](CLAUDE.md) at the repository root. It imports `AGENTS.md`. |
| Cursor, if you prefer project rules | Copy [`cursor/cartable.mdc`](cursor/cartable.mdc) to `.cursor/rules/`. It points to the `AGENTS.md` section, so add that section too. |
| Anything else | Put the section in whatever file the tool loads at startup, or paste it as the first message. |

Cursor also reads a root `CLAUDE.md`. With the import above, it may load the same rules twice, which is harmless.

The section assumes level 0, with cards in `cartable/cards/`. At level 1 and above, edit its first paragraph to say where your cards live and how agents reach them.

If a harness can't read files at all, it can't hold a cartable. That is a property of the harness, not something an adapter can fix.
