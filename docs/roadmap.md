# Roadmap

Cartable is a contract first. Everything below makes it easier to adopt, measure or plug into another tool, without making any tool mandatory.

## Done

- The contract, levels 0 to 3, the skill and the `AGENTS.md` adapters.
- The [`cartable` command](../cli/) for level 0, with the `done` rule enforced, multi-human prefixes, claims, approvers, and cryptographic [`verify-grants`](../cli/README.md#verify-grants).
- The zero-dependency [`cartable-mcp` stdio MCP server](mcp.md), read-only by default, with human-only grants kept off MCP.
- The reusable [`cartable` GitHub Action](../action.yml) (`cartable check` + optional `verify-grants`).
- The [instruction guard](instruction-guard.md) for shared repositories.
- The first [field report](field-report.md).
- The first run of the [public demo](../demo/2026-12-05/): the handover between harnesses worked; the card was too easy to test verification.
- A [second run](../demo/2026-12-06/) with two harder cards: plain controls on three harnesses met every hidden check, so these two synthetic cards could not test verification.

## Next

1. **Replay real refused cards**: cards from the board whose verifier refused the first attempt, anonymised and restarted from their original base, with several attempts per configuration. [Protocol](../demo/replay-refused-cards.md). It tests what the [field report](field-report.md) claims, which two synthetic cards could not ([first run](../demo/2026-12-05/), [second run](../demo/2026-12-06/)).
2. **Record whether verification ran in a separate session**, in the receipt format, so `cartable status … done` can refuse a self-verified card (the first demo run showed the command cannot tell today).
3. **`cartable stats`**: read the receipts of a folder of cards and print the field-report table, so anyone can publish their own numbers with the same method.
4. **Scorecards per worker configuration**: first-pass acceptance and refusal reasons per model and harness, computed from receipts rather than benchmarks.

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
