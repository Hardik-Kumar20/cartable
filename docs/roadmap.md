# Roadmap

Cartable is a contract first. Everything below makes it easier to adopt, measure or plug into another tool, without making any tool mandatory.

## Done

- The contract, levels 0 to 3, the skill and the `AGENTS.md` adapters.
- The [`cartable` command](../cli/) for level 0, with the `done` rule enforced.
- The [instruction guard](instruction-guard.md) for shared repositories.
- The first [field report](field-report.md).
- The first run of the [public demo](../demo/2026-12-05/): the handover between harnesses worked; the card was too easy to test verification.

## Next

1. **A harder demo card**, one that today's models get wrong on the first pass, with several attempts per configuration, so [one card, three harnesses](../demo/same-card-three-harnesses.md) can test the verification claim.
2. **Record whether verification ran in a separate session**, in the receipt format, so `cartable status … done` can refuse a self-verified card (the first demo run showed the command cannot tell today).
3. **`cartable stats`**: read the receipts of a folder of cards and print the field-report table, so anyone can publish their own numbers with the same method.
4. **Scorecards per worker configuration**: first-pass acceptance and refusal reasons per model and harness, computed from receipts rather than benchmarks.
5. **A `cartable check` GitHub Action**, so a pull request that closes a card without a verifier receipt fails CI.
6. **An MCP server for the command**, so any MCP client can open cards, append receipts and read grants without shell access.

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
