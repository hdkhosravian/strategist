# ADR 0003 · Reserve simulated provider usage before dispatch

**Scope** · PR 06, S045 and S091. This extends [local recovery](0002-job-recovery.md) for a single owner and journal. The implementation uses fictional integer credits. It grants no access to a model, browser or account. The optional reviewed route lets the owner select journal notes locally. Only the resulting digest reaches the adapter.

**Decision.** One explicit run links the case-independent budget and deadline. Independent caps on each case or delegated child would multiply spending authority. Reserve the full route bound, including internal retries, under the same SQLite writer lock as local job claims. Count outstanding reservations against the same three slots. Queue excess work. Never accept a caller's cheaper estimate for a route or start another run over unresolved work.

**Recovery contract.** Dispatch and provider confirmation are separate. A missing local receipt cannot establish zero usage. Hold the full reservation through outages, cancellation and expiry until an authoritative lookup settles the attempt. A negative lookup must fence the original dispatch before a new attempt. Release stale or revoked work from consideration independently of accounting. Acknowledgements and simulated completions cannot establish independent advice.

**Privacy and rollback.** Use synthetic inputs and uninformative aliases only. Keep the case version, route, task and brief digest together. Never persist a prompt or a credential here. Keep aggregate usage independent of case deletion. Test upgrades in a disposable home. Stop the run, resolve outstanding dispatches and retain a compatible reader. Do not restore an older journal to repeat work.

**Selection boundary.** The target case version alone misses revisions to a shared note in another case. Rebuild the minimal projection from the current journal before dispatch and again when reconciling the reply. Bind the permission to one run, task, reviewer, expiry and exact selected revisions. A missing or changed permission blocks the simulated review but cannot erase usage. Keep the simulation digest separate from live handoff approval.

**Limit.** Only a rehearsal can define its own authoritative provider state. A real route needs a verified billing ceiling, identity, permission checks, retry bounds, cancellation and a trustworthy status API. Ordinary chat, reviewed handoff, search and browser use remain outside this budget.
