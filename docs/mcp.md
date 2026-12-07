# Cartable MCP server (`cartable-mcp`)

`cartable-mcp` exposes the level-0 Cartable contract over **stdio JSON-RPC 2.0 (MCP)** with **zero external dependencies** (Python 3.10+ standard library only). Any MCP client — Claude Code, Codex, Cursor, T3 Code, Hermes, OpenCode — gets the exact same card, receipt, and lint rules as the `cartable` CLI, without shell scripting.

## Install

```bash
pip install ./cli
cartable-mcp --help
```

Or run directly from a clone without installing:

```bash
PYTHONPATH=/path/to/cartable/cli python3 -m cartable_cli.mcp_server --root /path/to/project --allow-mutations
```

## Security model (enforced in code)

- **Read-only by default.** Without `--allow-mutations`, only `cartable_list`, `cartable_show`, and `cartable_check` succeed. Every mutating tool fails closed with `mutation_disabled`.
- **No `cartable_grant` tool.** Permissions come from a human on the CLI (`cartable grant …`) or on the board — an agent can inspect permissions through `cartable_show`, never grant them to itself.
- **No `human` role over MCP.** `cartable_receipt` and `cartable_status` accept only `planner`, `worker`, `verifier`, and `orchestrator`.
- **Optional role scoping.** Pass `--allowed-roles worker` for a worker profile or `--allowed-roles verifier` for a verifier profile.
- **Pinned `--root`.** When `--root /path/to/project` is passed at startup, per-call `root` overrides are refused so an agent cannot read or edit cards outside that project.
- **Boundary note:** `cartable-mcp` enforces these rules on the MCP surface, not on direct shell or file-editing tools. If an agent can also edit `cartable/cards/*.md` directly on disk, run `cartable verify-grants --allowed-signers <out-of-repo-file>` in CI (or use a level-1 board with separate accounts) so unsigned or rogue-signed permission edits fail closed.

## Tools

| Tool | Mode | Purpose |
| --- | --- | --- |
| `cartable_list` | read-only | List cards (`id`, `status`, `owner`, `title`, `path`), optional `status` filter |
| `cartable_show` | read-only | Structured card summary, permissions, last receipt, and optional full `body` |
| `cartable_check` | read-only | Lint one card or all cards (`ok`, `findings` with `path`, `line`, `message`) |
| `cartable_init` | mutation | Create `cartable/cards/_template.md` and `cartable/memory/decisions.md` if missing |
| `cartable_open` | mutation | Open a new `draft` card with `title`, optional `outcome` and `prefix` |
| `cartable_receipt` | mutation | Append a contract section-5 receipt (`planner`, `worker`, `verifier`, `orchestrator`) |
| `cartable_status` | mutation | Move a card's state (`done` requires `orchestrator`, verifier `verified=yes` after last worker receipt, and valid `memory`) |
| `cartable_claim` | mutation | Claim ownership of a card (`ready → in_progress`) |
| `cartable_release` | mutation | Release ownership of a card |

## Client configuration

### Standard MCP JSON (Claude Code, Cursor, T3 Code, OpenCode, Hermes)

Read-only (safe default for planners or observers):

```json
{
  "mcpServers": {
    "cartable": {
      "command": "cartable-mcp",
      "args": ["--root", "/path/to/your/project"]
    }
  }
}
```

With card mutations enabled (orchestrator, worker, or verifier):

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

Scoped to a single role (for example, a worker profile that can only append worker receipts and escalate to `human_review`/`blocked`):

```json
{
  "mcpServers": {
    "cartable-worker": {
      "command": "cartable-mcp",
      "args": [
        "--root", "/path/to/your/project",
        "--allow-mutations",
        "--allowed-roles", "worker"
      ]
    }
  }
}
```

### Codex CLI (`~/.codex/config.toml`)

```toml
[mcp_servers.cartable]
command = "cartable-mcp"
args = ["--root", "/path/to/your/project", "--allow-mutations"]
```

### Humans still grant on the CLI

When a verifier passes commit `8c41d07`, the human records the grant outside MCP:

```bash
cartable grant 0001 merge=8c41d07
```

Then the orchestrator checks `cartable_show`, merges that exact commit, sets the `memory` line, and closes the card with `cartable_status(card_id="0001", state="done", as_role="orchestrator")`.
