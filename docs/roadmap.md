# Roadmap

Cartable is a contract first. Everything below makes it easier to adopt, measure or plug into another tool, without making any tool mandatory.

## Done

- The contract, levels 0 to 3, the skill and the `AGENTS.md` adapters.
- The [`cartable` command](../cli/) for level 0 (`init`, `open`, `update`, `list`, `show`, `receipt`, `grant`, `status`, `claim`, `release`, `check`, `verify-grants`, `stats`), with the `done` rule enforced, session-independence checks (`--session` / `--strict-session`), multi-human prefixes, claims, approvers, and hardened cryptographic [`verify-grants`](../cli/README.md#verify-grants) (covering revoked-grant merge replays, post-grant `Outcome`/`Scope`/`Rollback` drift, duplicate YAML keys, and `approvers.md`).
- `cartable stats` (with `--json` and opt-in `--by-worker` first-pass scorecards) so anyone can compute the field-report table from `cartable/cards/` with counts only.
- The zero-dependency [`cartable-mcp` stdio MCP server](mcp.md), read-only by default, with role-scoped `tools/list` filtering, `cartable_update`, `cartable_stats`, `cartable_verify_grants`, and human-only grants kept off MCP.
- The reusable [`cartable` GitHub Action](../action.yml) (`cartable check` + optional `--strict-session` and `verify-grants`).
- The [instruction guard](instruction-guard.md) for shared repositories.
- The first [field report](field-report.md).
- The first run of the [public demo](../demo/2026-12-05/): the handover between harnesses worked; the card was too easy to test verification.
- A [second run](../demo/2026-12-06/) with two harder cards: plain controls on three harnesses met every hidden check, so these two synthetic cards could not test verification.

## Next

1. **Replay real refused cards**: cards from the board whose verifier refused the first attempt, anonymised and restarted from their original base, with several attempts per configuration. [Protocol](../demo/replay-refused-cards.md). It tests what the [field report](field-report.md) claims, which two synthetic cards could not ([first run](../demo/2026-12-05/), [second run](../demo/2026-12-06/)).
2. **Publish `cartable-cli` to PyPI** so `pip install cartable-cli` / `uvx cartable-cli` works without a git URL.
3. **JSON receipt schema** beside the Markdown format, for tools that want to emit receipts directly.

## Adapters wanted

Each adapter is small and independent. Open an issue with the [adapter template](../.github/ISSUE_TEMPLATE/adapter.md) before you start.

| Kind | Wanted |
| --- | --- |
| Harness instructions | Gemini CLI, Windsurf, Cline, Aider, OpenCode, Zed: verify which file each one reads and add the matching adapter |
| Level 1 board | GitHub Projects, Linear, Plane, Kanboard, Kairélys: the same columns, receipts as comments, grant lines a tool can match |
| Level 2 queue | Any task queue agents can claim from, with the planner → worker → verifier hand-off |
| Level 3 memory | Notes systems other than Obsidian, with reviewable writes |

## Later

- Translations of the contract and the skill.
- A receipt schema (JSON) beside the Markdown format, for tools that want to emit receipts directly.
