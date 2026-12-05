# Roadmap

Cartable is a contract first. Everything below makes it easier to adopt, measure or plug into another tool, without making any tool mandatory.

## Done

- The contract, levels 0 to 3, the skill and the `AGENTS.md` adapters.
- The [`cartable` command](../cli/) for level 0, with the `done` rule enforced.
- The [instruction guard](instruction-guard.md) for shared repositories.
- The first [field report](field-report.md).

## Next

1. **Run the public demo**, [one card, three harnesses](../demo/same-card-three-harnesses.md), and publish the receipts.
2. **`cartable stats`**: read the receipts of a folder of cards and print the field-report table, so anyone can publish their own numbers with the same method.
3. **Scorecards per worker configuration**: first-pass acceptance and refusal reasons per model and harness, computed from receipts rather than benchmarks.
4. **A `cartable check` GitHub Action**, so a pull request that closes a card without a verifier receipt fails CI.
5. **An MCP server for the command**, so any MCP client can open cards, append receipts and read grants without shell access.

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
