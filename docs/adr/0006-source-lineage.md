# ADR 0006 · Keep simulated ancestry out of reusable notes

**Scope** · PR 08, [S030 and S023](../plan/Strategist-Plan.md). Extend the [local journal](../local-journal.md) for a trusted owner. The [forecast journal](0005-conditional-outcomes.md) stays independent. No automatic import, model calls or promotion.

## Decision

Register a case-scoped source alias before admitting content. A source is an observed root, a simulated root or a derivation with explicit parents. Only existing parents from the same case are valid. Source aliases and edges are immutable. Never store simulated text in this path. One blocked ancestor quarantines the entire derivation, even alongside real evidence. Repetitions cannot create independent roots. A later real interview needs a new alias and explicit approval.

Keep registration separate from admission. Require a reviewed, currently eligible note for each direct parent. A derived rationale cannot turn into a field observation. Provisional lessons retain the existing expiry, exception and observation or outcome requirement. Do not extend validity or sharing beyond an ancestor. Protect tracked aliases, notes and bases against edits through the ordinary journal API.

Withdrawing an alias blocks the whole dependent set, including previously approved notes. Apply the block before ranking, recall and prompt preparation, even on retrospective queries. Trace affected IDs without returning bodies. Keep ordinary single-note deletion for leaves. Require explicit subtree deletion when other tracked sources depend on a note. Whole-case deletion cascades to all records.

## Trade-offs and rollback

Content matching alone would conflate an independent real interview with a simulated quotation. Explicit edges can expose repeated origins without guessing identity. They cannot detect an omitted source, a dishonest declaration or manual copying under another alias. Untracked historical notes retain their existing behavior.

Use the existing journal transaction and opt into the new schema on registration. Test upgrades on a private copy. Older launchers reject the new schema. Stop admitting tracked notes before rollback and retain a compatible reader. Deleting a record cannot recall previously delivered content or erase unrelated backups.
