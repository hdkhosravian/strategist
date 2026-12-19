# ADR 0005 · Conditional forecasts and outcome eligibility

> **Superseded in part.** [ADR 0012](0012-repair.md) overrides conflicting operational details below. Where rollback or retry advice differs, follow ADR 0012: never auto-retry a dispatched digest, never downgrade data files and run earlier software only in a separate new home.

**Scope** · PR 08, [S024 and S025](../plan/Strategist-Plan.md). One private case, binary events and explicit local writes. Follow [continuity](../../skills/strategy-council/references/continuity.md). General journal notes remain narrative records. They do not silently become scored forecasts.

## Decision

Freeze a named cohort atomically before action. Pin case version, population, event aliases, conditional action, probability, resolution rule, evidence source and deadline. Register any comparison probability for the same event, population, action, rule and deadline at that point. Use a fixed denominator so missing results cannot disappear. Reject repeated event aliases in a case.

Keep the chosen and actual action separate. Record the effective time of the action and the observation separately from when each was entered. Keep append-only revisions with optimistic locking. An outcome correction cannot change a forecast. A report at an earlier knowledge cutoff must reproduce what was available then. The forecast remains about its original question when later notes change the case.

For an event occurring by a deadline, require an observed occurrence within the window or explicit evidence of nonoccurrence through the deadline. Silence is never a negative. Distinguish overdue, pending, censored, withdrawn and wrong-action observations. A changed action can have an observed result while its counterfactual stays unscored. Compute exact binary Brier loss and compare methods only on identical eligible rows. Report coverage and possible delay bias separately.

## Boundaries and rollback

Use aliases for sources and actions. Require explicit permission to persist, keep the data outside recall and reviewed handoff, and delete it with the case. An alias cannot authenticate evidence or detect undisclosed interventions. Do not mix simulations and observed cohorts or promote a score to a lesson, policy, actor ranking or causal claim.

A mutable total would lose the basis for earlier comparisons. A free-text forecast cannot enforce event identity or chronology. Use the existing SQLite writer transaction and enable the new tables on first successful freeze. Test upgrades on a private copy. Stop forecast writes and retain a compatible reader to roll back. Restoring a backup can undo corrections and deletion.
