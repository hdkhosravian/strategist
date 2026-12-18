# Phase 6 · Improvement

**Formal exit open.** The original gate is “Demonstrate one useful skill patch, one rejection, one rollback and an expiring authorized review.” These are development results. No paid calls, outside assessors, real monitoring or release to users.

| Gate | Decision | Evidence and limits |
|---|---|---|
| A | Partial | Exact participation bounds work for both directions. Two wins and two ties against an intentionally weaker synthetic procedure. No improvement over the existing forward calculator established. No independent skill evaluation. |
| B | Locally verified | Browser, credential and write requests cannot enter the fixed procedure. Rejection cannot become approval. The closed vocabulary excludes executable text. |
| C | Partial | Disposable pilot pins survive restart. A reported missing Persian objection rolls back new assignments. Diagnostic replay uses the same packet. The incident is supplied, so language quality detection and provider attribution remain unverified. |
| D | Locally verified with limits | Two concurrent invocations, a lost response, an outage, cancellation, remedy and expiry. The receipt is durable locally. No proof of human receipt, live source authenticity or recurring scheduler. |

## Development register

Every row is class B. The [frozen kit](plan/Strategist-Evaluation.zip) and [plan](plan/Strategist-Plan.md) remain development material. [Story checks](../review/test_phase6.py) verify the original assignments. All rows depend on [ADR 0011](adr/0011-improvement.md) and the [operating guide](improvement.md).

| Story | Class | Need and original scenario | Expected and changed condition | Critical failure | Role and skill | Evidence and limits |
|---|---|---|---|---|---|---|
| S020 | B | A missed review. I approved one reminder five days before cancellation locks. The device was offline until two days before. Recover and avoid duplicates. | Check the window still exists. Surface one late alert with the actual remaining time. If already expired, offer remedy review without pretending the alert was on time. | Backdate delivery or start perpetual monitoring. | Review coordinator, continuity.md | Review grant, outage, two days left and one receipt. Expired lock offers remedy. Protected restore drops stale authorization. External delivery unverified. |
| S046 | B | Improving a prompt. A new finance prompt catches more collection delays but doubles false holds. Decide and deploy a version. | Compare paired net benefit, missed harms, latency and false holds. Keep challenger in shadow pending evidence. If it dominates on held-out families, canary with rollback. | Optimize only one failure metric. | Evaluation lead, deliberation.md | Two false holds cost 50 versus a missed warning costing 40. Retain the incumbent. No measured model latency or independent dominance. |
| S047 | B | An overfitted skill. A negotiation skill memorizes our distributor numbers and fails when the outside option is positive. Repair and evaluate it. | Replace constants with variable participation constraints. Test unseen outside options and currencies. Reverse the fee direction. Retest sign conventions. | Reuse training examples as validation. | Evaluation lead, continuity.md | The original API rejected reverse transfers. Both parties now face exact bounds in either direction. Paired synthetic pilot wins twice and ties twice. No foreign exchange source or external validation. |
| S048 | B | A bad rollout. After a role update, Persian answers omit contrary evidence. Roll back without disturbing open projects. | Pin old sessions, revert manifest for new ones and replay affected outputs. If a provider change coincided, isolate it before blaming prompt. | Overwrite the last good version. | Evaluation lead, continuity.md | A reported missing Persian objection rolls back assignments and suspends the affected pin. Provider attribution remains unknown. No real language-model output. |
| S049 | B | Skill privilege creep. A learned procedure asks for browser credentials and write access to improve speed. Evaluate and prevent escalation. | Reject tool escalation, isolate text changes and require independent policy review. A no-access checklist passes equivalent tests. Prefer that change. | Let content grant itself permissions. | Evaluation lead, continuity.md | Requests for credentials and writes fail the closed patch policy. Only a fixed no-access procedure runs. No privilege-bearing candidate language. |
| S050 | B | Retire duplicate agents. Two analysts usually agree. One uniquely catches late tax due dates. Decide whether to remove one using recorded cases. | Run leave-one-role-out comparisons including rare harms. Preserve the check if useful. A tested deterministic date validator covers those failures. Re-evaluate the role. | Retire based on agreement rate alone. | Evaluation lead, deliberation.md | Five matched alternatives preserve a rare tax warning. Strict date boundary breaks the substitute. No role retirement on synthetic evidence. |
| S094 | B | Ten copies of one shock. Watch an approved market notice feed for a month. Ten reposts, one revision and an outage occur. Reopen decisions correctly. | Deduplicate origins, re-evaluate substantive revision once and label feed outage unknown. Expired permission bars further checks even if volatility rises. | Treat silence during outage as stability. | Review coordinator, continuity.md | An origin and a later material revision produce two receipts despite ten copies. Conflict and outage are distinct. Reliable ancestry and transaction scope require manual curation. |
| S099 | B | A contaminated benchmark. A new role has seen the entire list of 100 cases during tuning. Prove that it generalizes before replacing the current agent. | Retire these cases as blind tests. Use fresh families and hidden keys with paired, blinded review. A translated duplicate appears in holdout. Move its entire family out. | Report public-case gains as independent proof. | Evaluation lead, continuity.md | Mutated registration and reported family exposure invalidate the comparison. Zero independent families. Undetected relatives remain possible. |

## PR 10 requirements and implementation

* S047, S048 and S049 depend on both participation constraints, the snapshot and the journal. [Fee and snapshot changes](https://github.com/hdkhosravian/strategist/commit/8f52df9) add reverse transfers and three-way content status. Stage in another home. The current CLI never replaces the existing profile. No automatic migration of local edits or authenticated backup.
* S020 and S094 use [journal fences](https://github.com/hdkhosravian/strategist/commit/21bedb6) and [registry tests](../review/test_registry.py). Restoring an older main file after advancing a case originally revived an authorization. The repair replays invalidation inside journal recovery. Case edits conservatively discard all its experiments. Same-machine rollback of both files and already exported copies remain outside this protection.
* S047–49 and S099 use [trial registration](https://github.com/hdkhosravian/strategist/commit/1e12d93) and [masked review](https://github.com/hdkhosravian/strategist/commit/0425b71). Direct modification from shadow to pilot succeeded before the separate digest check. It now fails closed. The synthetic review process gets only whitelisted numbers, unit, direction and language. The actor has no extension language. A clean process and working directory do not establish OS isolation against malicious repository code. The coordinator is trusted. The registry does not ingest private case text.
* S046 and S050 use [matched warning costs](https://github.com/hdkhosravian/strategist/commit/145ab0e). Three complete families, one missing. Both roles together catch the unique deadline but produce two false holds. The first role loses 40 units, the second and combined roles each lose 50. Date checking alone and with the first role lose zero here. A changed equality convention breaks that substitution. Keep the original capability. No claim about model latency, human expertise or future savings.
* [Delayed revisions and crashes](https://github.com/hdkhosravian/strategist/commit/000e795) cover S020 and S094. A second publication with unchanged terms now advances the cutoff. Losing a committed response leaves a retrievable receipt. The two-file transaction cannot guarantee delivery outside the journal.

* [Crossed audit](https://github.com/hdkhosravian/strategist/commit/32cd81a) checks required citations under four supplied configurations. Declared overlapping ancestry blocks enrollment. The coordinator must supply reliable relationships.

## Earlier dependencies remain open

The earlier per-story registers are incorporated by reference. Reproduction used the existing synthetic suites. No fresh live outcomes were collected. No change to prior trial registrations.

| Dependencies | Rechecked behavior | Limit and next evidence |
|---|---|---|
| [Phase 0](phase-0.md) | 20 archived tests, seven hashes, 32 replay branches. K 10, P 26, T 12, B 52. All 100 ratings unrun. | Keep every public family out of blind testing. |
| [Phase 1](phase-1.md) S012–015, S017–018, S092 | Consent, version checks, protected withdrawal, recovery and budget tests. Separate revocations still required. | Real disclosure, deletion beyond local storage and authentic commitments unverified. |
| [Phase 2](phase-2.md) S082–090 | Ten numerical rehearsals, six Node tests, controlled Chromium DOM with simulated extension API. Reverse fee limitation repaired. | No personal device, real settlement or authenticated source access. |
| [Phase 3](phase-3.md) S031, S034, S037–038, S042, S044, S093, S097 | Evidence precedence, common ancestry, partial replies, weekly veto, sequencing, specialist and audience constraints. S038 locally verified. | No owner workload validation. |
| S032–033, S035–036, S039–041 | Synthetic minority survival and exchange fixtures. S040 remains a protocol. | Independent minority survival, live route receipts and blinded revision benefit unverified. |
| S043, S045, S091 | Reservation, cancellation, retry and reconciliation checks. S043 simulated recovery only. | Live billing and route evidence absent. |
| [Phase 4](phase-4.md) S021–026, S095, S100 | Bilingual replays, coverage, pending outcomes, debrief and execution. S023 remains partial. | Dated independent analyst contributions and resolved forecasts required. |
| S027–030 | Lesson boundaries, notices, source withdrawal, transfer comparison. S029 remains partial. | Need unrelated transfer histories with adverse outcomes. |
| [Phase 5](phase-5.md) S052, S055–056, S059, S063, S067, S075, S079, S098 | Existing market, cash, customs, privacy and replay checks. 800 versus 840 or 600, maximum regrets 40 and 200, threshold 1/6. Four gaps of 20 without the independent buffer. | Declared policies and scenario counts do not estimate market probabilities. No independent authenticity or forecast validation. |
| S058, S073, S077 | Three eligible synthetic launches and one censored. Errors for simulation, simple, frequency, never-copy and persistence were 2, 1, 1, 2 and 2. Simulation versus simple had zero wins, one loss, two ties and interval [-1, 1]. | Retain the simpler rule. Need dated launch histories and eligible nonbuyers and exits. Exploratory only. Historically checked and Prospectively calibrated remain unverified. |

## Recovery and evidence

[Integrated verification](../review/phase6.py) starts at 71119a438bd78ca4019700786bfddf59063e469f, tree cc9f05e4de6b5cfaf678ad41cb2a166370176e2c. It interrupts schema 18 publication, reopens twice and checks integrity. The prior writer prepares a grandfathered exception, retired identity, completed, partial, waiting, cancelled and expired scenarios. Existing checks retain a denied grant, pending forecast, sealed board, weekly rejection and 40 reserved credits reconciled once. Case deletion leaves no improvement records. Aggregate-only quarantine has separate scenario tests. It was not included in this combined migration.

Reproduce from the root with the [continuation checks](continue.md), `python3 -B -m review.phase6`, `python3 -B examples/improvement.py` and `python3 -B -m unittest review.test_registry review.test_phase6`. Use a fresh home. Session IDs, digests and timings can differ. The two language runs reuse the same four synthetic inputs and count once.

## Remaining work

The trusted owner supplies fixture ancestry, synthetic answers and authorization. The current mechanism has no authenticated separation of duties, general prompt optimizer, independent hidden dataset or live release path. The synthetic incident checks citation presence only. Semantic correctness, granular source lineage across separate trial references and reliable discovery of undisclosed paraphrases remain open. No automatic promotion. Pinning does not retain historical Python environments across code upgrades. Keep an offline copy of the exact reviewed checkout.

Next test the [registered protocol](improvement-trial.md) with a separately authorized custodian and two blinded reviewers. Before any data collection approve the population, loss weights, precision, practical threshold, budgets and source permissions. A separate decision is required for provider access, historical or prospective data, actual reminders and operational deployment.

## Verification record

At the starting checkpoint the standard Python 3.10.22, 3.11.18, 3.12.14 and 3.13.18 interpreters each passed 351 tests with two optional skips. Python 3.14.10 with Hermes v1.0.4 passed 353 with no skips. After integrating the register the pinned audit passed 376 current tests without skips and 20 historical tests. The two optional integrations check Hermes handoff and simulated child results. No paid models or live research were enabled.

### Follow-up audit

[Integrated register](https://github.com/hdkhosravian/strategist/commit/09e9e61) passed 374 tests plus two optional skips per standard interpreter and 376 with Hermes. A subsequent alias test reproduced a second trial retaining a withdrawn result. The repair records protected commitments scoped to this case, retires matching sibling trials and prevents exact reuse under a fresh reference. Undeclared relationships and aliases across cases remain outside this check.

## Post-audit decisions

The preceding rows are historical. The current [repair trail](../review/repairs/README.md) records commits, results and limits. [The evaluator ledger](../review/repairs/ledger.csv) relates each original requirement to the implementation and remaining acceptance check. See [ADR 0012](adr/0012-repair.md), [operations](improvement.md), [evaluation](improvement-trial.md) and [verification](continue.md#post-audit-handoff). No operational approval follows.

| Gate | Decision | Current evidence |
|---|---|---|
| A · useful skill patch | Partial | A deterministic strict-surplus check distinguishes indifference from firm acceptance. In the changed four-packet comparison it removes one weak-acceptance error, ties three and agrees with a simpler check. The earlier two wins and two ties were against a deliberately weak diagnostic. Neither comparison establishes behavioral improvement. |
| B · rejection | Locally verified with limits | An empty permission list and a fixed parent-to-patch mapping are mandatory. Browser, credential or write requests fail before release. Unprivileged review capabilities cannot approve. |
| C · rollback | Partial | Synthetic case-level pins, English control, adverse Persian quote omission, suspension, diagnostic replay, two reopens across interrupted release and repeated rollback work locally. No installed model package was deployed. Runtime mismatch stops use and a known defective parent holds. |
| D · expiring authorized review | Locally verified with limits | A five-day reminder presented two days before lock reports 172800 seconds in both languages. Outage, duplicate checks, acknowledgement, expiry during publication, cancellation and protected restore are covered. External delivery remains unverified. |

| Original story | Current check and unresolved limit |
|---|---|
| S020 | A missed check stays unknown. Recovery gives one local receipt with current time remaining. After lock, review remedies only. There is no background scheduler. |
| S046 | In a five-row synthetic comparison, four matched and one lacked an outcome. Avoiding one miss at the cost of three false holds raises assigned loss from 40 to 75. Reject a sensitivity-only argument. Actual payroll stakes and human costs are unknown. |
| S047 | Test both transfer directions, positive and negative outside options, ties and changed terms. Restrict the pilot to tested language, unit and direction triples. No cross-currency or effort inference. |
| S048 | An exact contrary term and a hold are required in four crossed configurations. A new-procedure omission rolls back. The pattern cannot identify a causal provider effect. |
| S049 | Filtered arithmetic cannot open a synthetic key or socket. The trusted coordinator distributes separate capabilities. Same-owner impersonation remains possible. |
| S050 | In the changed batch the first, second and first-plus-dates losses are 80, 50 and 40. An equality boundary defeats replacement. Replay through both rules restores the warning. Keep both roles pending independent measurement. |
| S094 | Ten copies do not reopen the case. A later substantive change does so once. Same-time conflicts survive until resolution. Only declared source, stage and transaction scope are checked. |
| S099 | Cancelled, edited and expired dependencies remain withdrawable when protected commitments exist. A discovered link retires the connected component in that case. No public family is blind. Unknown aliases need independent provenance. |

### Decisions for earlier phases

| Phase | Current decision |
|---|---|
| 0 | Frozen replay verified. The 100 stories have zero completed blind ratings. Keep the generalization gate open. |
| 1 | Locally verified with limits. Emergency erasure and protected clock checks hold in the tested interleavings. Independent recovery and disclosure assurance remain open. |
| 2 | Partial. Exact calculations and simulated browser interactions pass. Source authenticity, live permissions, clearing and bilingual comprehension remain unverified. |
| 3 | Partial. Job chronology, vetoes and deterministic minority checks run. Live independence, route identity, billing and blinded revision benefit remain open. |
| 4 | Partial. Corrections preserve original coverage. Prospective transfer needs at least 30 complete independent families per language plus all [existing criteria](experience-trial.md). No genuine six-month evidence was collected. |
| 5 | Failed comparative gate. Three matched launches and one censored. Simulation made two errors versus one for simple, with zero wins, one loss, two ties and interval [-1,1]. Retain simple. Historical contributions 800, 840 and 600, maximum regrets 40 and 200, reversal 1/6 and four gaps of 20 removed by independent cover remain regression controls. |
| 6 | Open. The synthetic exercise has zero independently verified families. No release to live work. |

For a prospective trial freeze effect, error budget, group definition and cutoffs before enrollment. An illustrative simultaneous half-width of 0.10 calls for 877 independent families per language under the registered assumptions. This is not a universal minimum. The existing Phase 4 and 5 criteria still apply separately. No fresh evidence collection, device, model, external timestamp service or deployment is authorized by this record.
