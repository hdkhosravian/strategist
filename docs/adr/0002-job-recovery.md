# ADR 0002 · Recover interrupted worker jobs before retry

> **Superseded in part.** [ADR 0012](0012-repair.md) overrides conflicting operational details below. Where rollback or retry advice differs, follow ADR 0012: never auto-retry a dispatched digest, never downgrade data files and run earlier software only in a separate new home.

**Scope** · PR 06, offline execution controller. See the [plan](../plan/Strategist-Plan.md), [implementation notes](../implementation.md) and [local source decision](0001-local-source-review.md). This decision covers one trusted owner and one private journal. Remote providers remain outside this milestone.

## Decision

Use the existing SQLite writer transaction for job identity, capacity reservations and event history. Enable the job tables on the first explicitly saved job. Preserve the existing journal for owners who do not use jobs.

- Bind each logical job to a case, case version, task, purpose, role and canonical input digest. Repeated submissions return the same job. Changing a lot requires an explicit replacement of the current revision. Editing the entire case invalidates its old work.
- Limit active leases across the journal to three. Every attempt has its own token. Losing a lease before dispatch allows a new claim. Losing it after dispatch produces an unknown outcome that still occupies a slot.
- Separate a committed dispatch, an acknowledgement, a worker receipt and an accepted result. Only the local deterministic worker may produce a receipt. It cannot issue new jobs, invoke a model, access a browser or spend money. External worker routes remain disabled.
- Reconcile uncertain work under the writer lock. For this local worker, absence of a receipt is meaningful only after fencing the previous attempt. An external provider needs its own authoritative lookup. Never infer that a remote request was free or safe to repeat from silence.
- Quarantine results after cancellation, case edits or the decision deadline. Store only task aliases, receipt metadata and narrow calculation summaries. Keep the original payload outside the database. Deleting a case must remove its jobs and receipts.

## Alternatives and consequences

A memory-only queue loses ownership on restart. A separate service adds another failure boundary before we have measured a need. SQLite serializes state transitions and the short local calculation. This demonstrates concurrency control without establishing simultaneous remote inference. The three-slot cap applies per journal. The test route consumes zero paid calls. It does not enforce provider billing limits.

## Acceptance and rollback

| Story | Required evidence |
|---|---|
| S043 | Run 27 independent lots in waves, recover interrupted attempts and reopen only the revised lot. |
| S045 | Competing cases share reservations. Refuse external routes and worker escalation. |
| S091 | An acknowledgement has no answer. Recover a committed receipt without rerunning the calculation. Reject mismatched identity and isolate obsolete results. |

Use disposable homes for migrations and recovery tests. To roll back, stop new dispatches, reconcile pending attempts and keep the compatible journal reader. A backup can revive cancelled work. Never use an old copy to automatically replay a queue.
