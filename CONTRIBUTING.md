# Contributing to Cartable

Cartable is small on purpose: one contract, a few documents, a command with no dependencies. The most useful contributions make it work with one more tool, or make it easier to measure.

## Good first contributions

- **An adapter for a harness you use.** Check which instruction file it really reads (and whether it follows imports), then add it to [`adapters/`](adapters/) with a note on how you verified it.
- **A board adapter** (GitHub Projects, Linear, Plane, Kanboard…): columns for the states, receipts as comments, grant lines a tool can match. Describe it the way [docs/vikunja.md](docs/vikunja.md) does.
- **Your own field report.** Run a few weeks of work through cards and publish the counts, with method and limits, like [docs/field-report.md](docs/field-report.md). Negative results are welcome.
- **A run of the demo** ([protocol](demo/same-card-three-harnesses.md), results of the [first](demo/2026-12-05/) and [second](demo/2026-12-06/) runs) with harnesses we have not tried, or with a card today's models get wrong on the first pass.
- **Anything on the [roadmap](docs/roadmap.md).**

Open an issue first for anything larger than a typo, using one of the [templates](.github/ISSUE_TEMPLATE/).

## How we work here

We use the contract on itself:

- A non-trivial pull request carries a card: copy [`cartable/cards/_template.md`](cartable/cards/_template.md) into the PR description, or add the card file to the PR.
- If an agent wrote the change, say which harness and model, and keep its receipt. Agent contributions are welcome; unverified ones are not.
- The PR is verified by someone other than its author before it is merged.
- Changes to [`adapters/AGENTS.md`](adapters/AGENTS.md), the skill or the contract change what other people's agents will obey. They get a slower review, and the PR says which rule changes and why.

## Principles

- **Contract first.** A tool is welcome if it implements the contract. A feature that only works with one vendor's tool goes in an adapter, not in the core.
- **Every tool optional.** Level 0 must keep working with files and git alone.
- **Measured, not claimed.** What was not measured is `unknown`. Figures come with their method and limits.
- **No secrets, no private paths, no personal data** in cards, receipts, examples or reports. The test suite scans every tracked file for leaks.

## Development

```bash
python -m pytest -q tests            # repository checks, including the leak scan
cd cli && python -m pytest -q        # the cartable command
```

Python 3.10 or newer, no runtime dependencies.

By contributing, you agree that your contribution is licensed under the [MIT licence](LICENSE).
