# Phase 4 · Experience

**Exit remains open.** The four engineering gates have local evidence on declared synthetic cases. Prospective improvement, independent judgments, real source verification and actual six-month outcomes remain unverified. Phase 3 has its [own open decision](phase-3.md). No later phase is included.

## Acceptance register

Each ID refers to the same entry in the [plan](plan/Strategist-Plan.md) and [frozen development kit](plan/Strategist-Evaluation.zip). P denotes original prompt guidance and B an original engineering gap. The [register check](../review/test_phase4.py) compares both phases, including changed facts and critical errors. [ADR 0009](adr/0009-experience.md) governs all new local work. Apply [0005](adr/0005-conditional-outcomes.md) to forecasts, [0006](adr/0006-source-lineage.md) to tracked evidence, [0007](adr/0007-warranty-review.md) to warranty transfer and [0008](adr/0008-phase-three.md) to objective changes.

| Story | Class | Need and critical error | Operation, changed fact and acceptance evidence | Decision and limit |
|---|---|---|---|---|
| S021 | P | Review lucky success without rewarding a skipped control. | [Debrief](../council/experience.py), [execution tests](../review/test_experience.py), D. A realized 100 toman and 0.09 loss coexist with an omitted supply check and rival closure. The reliable-supply control removes the timing warning. | Locally verified with limits. Incremental attribution needs comparable external observations. |
| S022 | B | Check repetition without turning reports into independent causes. | [Handoffs](lessons.md), [tests](../review/test_experience.py), D/F. Three late handoffs over four projects months apart and one timely control. One vendor narrows scope. Four of five observed leaves recurrence unknown. Withdrawing the control removes the question. | Locally verified with limits. Project, team, denominator and vendor identities are declared. |
| S023 | B | Link a warning to claims without promoting the analyst. | [Warranty](../council/lessons.py), [tests](../review/test_lessons.py), A. Net 120 consumes margin 100. A second 200-rial exposure requires independently declared coverage. Reject wrong bid, unit, period or deductible. Withdrawal removes credit for the prior review. | Partial. Verify policies, invoices and prospective performance on fresh bids. |
| S024 | B | Do not score support that was never provided. | [Forecasts](../council/outcomes.py), [tests](../review/test_outcomes.py), B. Doubled support retains renewal with null loss. Unchanged support at 0.70 scores 0.09. A missing withdrawal after restore now blocks scoring. | Locally verified with limits. Operator establishes action and evidence. |
| S025 | B | Do not impute pending decisions. | [Cohort tests](../review/test_outcomes.py), B. Six of ten resolved, 0.09 versus 0.25. Two mature negatives yield eight of ten, 0.19 versus 0.3475. Two overdue remain unscored. | Locally verified. Delay bias remains possible. |
| S026 | P | Separate design failure from exposure. | [Execution tests](../review/test_experience.py), D. Five deliveries among ten trigger audit. Conflicting accounts withhold execution. Corrected full deployment with a regional stall prompts a dependency check. | Locally verified with limits. No per-user causal estimate. |
| S027 | B | Preserve a regression without the private PDF. | [Extraction](lessons.md), [source tests](../review/test_sources.py), [redaction checks](../review/test_experience.py), D. Reported +20% becomes −10% after exclusions. Missing qualification blocks growth. A complete unadjusted HTML control gives +20%. | Locally verified with limits. Transcribed evidence and sign reversal only. No parser or automatic rollout. |
| S028 | B | Replace obsolete settlement timing without rewriting history. | [Settlement](../council/settlement.py), [tests](../review/test_settlement.py), C/H. A late notice, closure and cutoff move Dec 4 to Dec 10, exposing 80 rials. A grandfathered contract keeps 24 hours. Conflict holds until corrected. Reopen, erase and restore checked. | Locally verified with limits. Registered UTC plans and operator-approved calendars only. |
| S029 | B | Count harmful transfer instead of retrieval frequency. | [Transfer](../council/transfer.py), [paired tests](../review/test_transfer.py), E/F. Changing copying cost from 9 to 7 against benefit 8 flips applicability. Check unrelated mechanism, corrected limit, expiry, withdrawal and missing arm. | Partial. Matched synthetic arithmetic verified. Independent behavioral benefit unknown. |
| S030 | B | Prevent simulated repetition becoming field evidence. | [Source graph](lineage.md), [tests](../review/test_lineage.py), A/D/F. Five repetitions and mixed ancestry stay quarantined. Fresh consent and identity required. Reject task handles. Withhold summaries of obsolete advice and lost corrections. | Locally verified with limits. No detection of undisclosed manual copying. |
| S095 | B | Avoid ranking selective coverage by raw accuracy. | [Calibration](../council/calibration.py), [tests](../review/test_outcomes.py), B. Half versus full coverage, one matched result, declared abstention loss 0.4. Equal coverage required on the next two. Absent costs remain unknown. | Locally verified with limits. No future ranking on sparse bins. |
| S100 | B | Reconstruct the choice without crediting rejected advice. | [Two CLI replays](../review/phase4.py), B/D/E/F/G. January dissent and stay recommendation, February switch, July failure, revoked evidence, denied handoff, adverse second case and fresh independent alias. | Locally verified with limits. Simulated dates and declared origins only. |

## Tested revisions on main

- A · [a1570d1](https://github.com/hdkhosravian/strategist/commit/a1570d193c181eb93c698b58c72a0fa06079200c) retains warranty, source graph and conditional scoring.
- B · [3e4035b](https://github.com/hdkhosravian/strategist/commit/3e4035bcab7ac4a56824d0ed20c058fc89f01e04) adds matched forecasts, tracked inputs and recovery checks.
- C · [bc8b1b7](https://github.com/hdkhosravian/strategist/commit/bc8b1b7951f8d64abc9b1218757c9a2d332a6bd5) adds settlement review.
- D · [97f693f](https://github.com/hdkhosravian/strategist/commit/97f693f7afba19b8da88d653db3db9aa44a3be98) adds execution, recurrence and failure review.
- E · [4a1ec54](https://github.com/hdkhosravian/strategist/commit/4a1ec54b6dc5bc6746db6f00007b624a7ddec6cc) compares permitted transfer.
- F · [8784271](https://github.com/hdkhosravian/strategist/commit/8784271942fc36344ba7e567efe32e1d866004e1) blocks contradicted questions and stale corrections.

- G · [c8f9ae9](https://github.com/hdkhosravian/strategist/commit/c8f9ae9f4c198f6785c58c58156f59f3d32200a3) adds the upgrade and bilingual six-month replay.
- H · [90a03c3](https://github.com/hdkhosravian/strategist/commit/90a03c3e6365bcd9abdcd645170164579e0386bd) withholds revoked contract identifiers even on historical reports.

## Evidence at the four gates

1. **Eligible resolution verified locally.** In both languages the synthetic Jan 1 forecast assigns 0.8 to on-time delivery following a switch. The action log records a Feb 1 switch. The delivery log establishes nonoccurrence through July 1. Squared loss is (0.8 − 0)² = 0.64.
2. **Wrong-action exclusion verified locally.** The same reported outcome remains visible under the stay condition. The state is inapplicable and the loss null. No council credit or inferred counterfactual.
3. **Harm detection locally verified with limits.** In each language the synthetic evaluator uses two matched decisions and one missing pair. The episode rescues one and harms one, net zero. The scoped question rescues one with one unchanged and no harms. The scripted relevance check finds two of four labels within five. No obsolete, irrelevant or disclosure flags were supplied in that run. Injecting a disclosure on an incomplete triplet blocks release. These are arithmetic checks using artificial labels. No measured improvement. Keep current facts as the default.
4. **Withdrawal verified locally.** The trace includes an outcome, question and dependent summary. After withdrawal and after a main-file restore, ranked recall omits them, the preview refuses the old selection and the comparison withholds the augmented arms. A new admitted source requires a new question. No retraction of previously delivered copies is claimed.

## Reproduce and recover

Run the [continuation checks](continue.md) and `python3 -B -m review.phase4` from the trusted repository with the original Git objects. The replay starts the exact a1570d1 launcher, creates a disposable schema 15 journal, kills a migration process before version publication and checks rollback. A separate contract opts into schema 16. Two fresh reads check the Persian provisional lesson, withdrawn source, pending forecast, denied permission, sealed review, weekly veto and 40 outstanding simulated credits. Two reconciliations charge 40 once. Foreign keys, SQLite integrity and case deletion are checked. The bilingual CLI uses a test-process clock. No production clock override exists.

Keep the current protection file and compatible launcher. Follow [recovery instructions](phase-1.md#recovery-and-compatibility) before any real migration. Do not run older clients on newer protection markers. Rolling both files back together is undetectable. Deletion receipts cover the active ledger only. New workflows grant no authority to send, install, schedule or spend.

**Next acceptance** · Use the [registered protocol](experience-trial.md) with genuinely new families, independent judges and authorization for exactly the permitted evidence. Validate unseen warranty exceptions and adverse price transfers. Check corrected cases in both languages and obtain real action and horizon evidence before any prospective claim. Remain at Phase 4.

## Verification record

At [c8f9ae9](https://github.com/hdkhosravian/strategist/commit/c8f9ae9f4c198f6785c58c58156f59f3d32200a3), tree `d7d3c7957e493016b294943a418b33968e87d21f`, the pinned Hermes v1.0.4 checkout at `3158e0779add50282a6fa69e16e4eb2a26a9a623` passed 302 of 302 on Python 3.14.10. Python 3.10.22, 3.11.18, 3.12.14 and 3.13.18 each passed 300 and skipped only the two Hermes integrations. The Phase 0 reproduction matched 20 historical tests, seven reference hashes, 32 replay branches and 100 unrun ratings. K 10, P 26, T 12, B 52. The archive SHA-256 remained `d7ce88c950f5c97944fdbe6f6032a43c5721103c1f3fc6734af7a91b308a60a8`. No ratings were assigned.

Ten numerical rehearsals, the d5d3418 upgrade through schema 15, all six examples, six Node tests, the synthetic Chromium replay and the separate Phase 4 rehearsal passed. The browser fixture simulates extension APIs. No real device, account, provider, original document or live analyst was used. The production profile was untouched.

The final adverse report check found that an unavailable plan retained its contract alias. [90a03c3](https://github.com/hdkhosravian/strategist/commit/90a03c3e6365bcd9abdcd645170164579e0386bd), tree `ee15656512b89918f23c302f4a18f2bae031b157`, removed that disclosure. All 303 tests passed with pinned Hermes and the Phase 4 replay produced identical results. Read the register and verify the fetched head before resuming.

A subsequent two-case regression exposed an incoming lesson and summary despite the recipient's active settlement notice. The [recipient test](../review/test_settlement.py) now checks both exclusions, continued visibility at the origin and restored eligibility after expiry. This is a conservative suspension of generic advice. Contract exceptions still require the dated screen.

## Integrated runtime checkpoint

On `main` at [9ab651c](https://github.com/hdkhosravian/strategist/commit/9ab651cf2a8328f462017b7d319dd3b0c91a8f21), tree `7e583283b2d87f6bbb9c4f503086fa52f1a728cf`, the recipient regression brought the suite to 304 tests. The [continuation commands](continue.md#verify-the-starting-point) produced the following results.

| Python | Passed | Skipped | Failed |
|---|---:|---:|---:|
| 3.10.22 | 302 | 2 | 0 |
| 3.11.18 | 302 | 2 | 0 |
| 3.12.14 | 302 | 2 | 0 |
| 3.13.18 | 302 | 2 | 0 |
| 3.14.10 with pinned Hermes | 304 | 0 | 0 |

Only the two optional Hermes integrations were skipped on the other interpreters. Phase 0 reproduced the historical counts above. The Phase 1 consent, expiry, restoration and timeline scenarios passed. The ten numerical checks, both launcher upgrade paths, six examples, six Node tests and controlled Chromium fixture passed. The Persian and English CLI replays reproduced the same results after the settlement fixes. All data was disposable. No independent ratings, live trials or billing evidence were collected.

For the next test, freeze the [trial registry](experience-trial.md) independently before observing new outcomes. Keep current facts as the default. Neither phase has an exit decision permitting release.

**S030 recovery follow-up.** The [lineage regressions](../review/test_lineage.py) restore snapshots before registration and before admission. Reusing an erased synthetic root or descendant as observed evidence, a manual record or a [forecast source](../review/test_outcomes.py) is refused. A fresh identifier and the same alias in an independent case remain available. [ADR 0009](adr/0009-experience.md) explains the protection history required. Undeclared copying and historical deletions without markers remain unverifiable.

**S029 follow-up.** The [trial protocol](experience-trial.md) now defines a pinned case registry and simultaneous lower confidence bounds. The scorer reports the numerical criteria separately from permission to release. Independent adjudication and new families are still required. The [preceding runtime checkpoint](https://github.com/hdkhosravian/strategist/commit/bf681bc3bb7dd73146d3c9565232c6e6358a483d) passed 311 tests with pinned Hermes and 309 with two optional skips on each other supported interpreter. Both migration replays, the six examples and the controlled browser checks passed.


## Dependency verification before simulation

On 592ff1f, 312 tests passed with pinned Hermes and 310 passed with the two optional skips on each other supported interpreter. This includes the registered transfer checks, recipient suspension, retired aliases and both chronology regressions. [Phase 5](phase-5.md) documents the subsequent quarantine and receipt fixes. The later development authorization did not change this phase's exit decision.
