# ADR 0004 · Local first passes and constraint checks

**Scope** · PR 07, [S032 and S038](../plan/Strategist-Plan.md). Extend the single-owner journal with explicit local rehearsals. [Provider receipts](0003-provider-simulation.md) record usage. They cannot establish who authored a statement or whether a source is true.

## Decision

- Keep initial findings private until all assigned slots have replied. The controller issues one random capability per slot, stores only its digest and derives the sender. Bind every finding to the same frozen case version, board and source register. Accept bounded public claims only. Never copy a journal narrative into an assignment.
- Require an explicit nonauthor objection and the targeted author's cited response for contested payment terms. Report unique evidence and unresolved disagreement. Apply the declared buyer scope of a signed amendment before comparing a payment delay with runway. A count of votes has no evidentiary weight.
- Check every proposed weekly schedule against the frozen owner limits. Preserve failed proposals and prior limits. Only an explicit owner amendment may change a limit for a specified week. Keep an audit trail of the exact checks reused and recomputed.
- Do not infer independence, document authenticity, authorization for real dispatch or successful advice from these exercises. The local operator controls all fixtures and can see the database. A live implementation needs isolated contexts and verified sender receipts.

## Alternatives and rollback

A shared transcript leaks earlier conclusions. A stateless comparison allows a later edit to silently omit a constraint. Use append-only submissions under the existing writer lock, scoped by case with cascading deletion. A case edit closes the prior exercise for decisions. Test opt-in upgrades on a private copy. Stop using these operations on rollback and retain a compatible reader. Keep personal notes, source documents, credentials and model traces out of fixtures.
