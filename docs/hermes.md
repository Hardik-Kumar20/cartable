# Level 2 in practice: a queue with a planner and isolated workers

The board is for humans. The queue is where agents pick up work, in order, with dependencies. We use the Kanban of [Hermes Agent](https://github.com/NousResearch/hermes-agent); the pattern below works with any queue that supports task dependencies and per-task workspaces.

## Shape of one card in the queue

```text
anchor (orchestrator)          not executed; stays open while the card lives
  └─ planner task              read-only; produces the plan and picks the worker
       └─ worker task          depends on the planner; runs in its own branch
```

- **The anchor** is a placeholder task that represents the orchestrator in the queue, so that every task of the card hangs from one parent. It is never dispatched and never blocks the worker.
- **The planner** ("judge") gets read-only tools: read files, search. It checks the scope against the code, lists risks and required checks, and names the worker that should do the job. Its verdict is the plan of record.
- **The worker** starts only once the planner has finished. It works in a dedicated branch and workspace (`<prefix>/<card>/<worker>`), and finishes with a receipt: diff, commands run and their results, limits.
- **Verification** is not a queue task by default: the orchestrator runs it, or dispatches it as a separate task with its own mandate. Either way, it does not reuse the worker's context.

When the card is created, a candidate worker can be queued right away behind the planner. If the planner picks a different worker, the candidate is closed without running (marked as replaced) and the right one is queued. A changed choice is normal and does not need a human.

## Workers are configured, not guessed

Which workers exist, which one is the default and which ones need a reason is configuration, versioned next to the queue. See [`examples/workers.example.yaml`](../examples/workers.example.yaml) for the kind of settings involved; it illustrates the shape, it is not Hermes Agent's own file format.

Rules:

- **The name of a profile proves nothing.** The model that ran is the one in the run's traces. Receipts report the observed model.
- **No silent fallback.** If a worker's provider fails, the task fails with evidence. A switch to another worker is a decision with a written reason.
- **Retries keep their evidence.** A technical failure can be retried on the same worker within the card's budget (or the queue's default when the card sets none). A semantic failure is escalated with a reason.
- **Promote a new model on measurements**, not on announcements. Compare it with the current worker on representative cards: time to verification, first-pass success, retries, human interventions, cost. Keep a way back.

## Keep the work going without watching it

A long-running service picks up tasks as soon as they are ready, so work continues when nobody has a terminal open. A short-lived shell never dispatches real work.

Watching progress should not cost model calls. A plain script follows the queue's events and wakes the orchestrator only when something needs it: a blocked task, a finished worker, a final verdict. Normal progress triggers nothing.

When the orchestrator wakes up, it reads the card and the new event, not the whole queue.
