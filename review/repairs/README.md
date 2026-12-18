# Cross-phase regression record

**Decision — retain local, human-reviewed use only.** No phase has independent operational acceptance. The [ledger](ledger.csv) covers all fourteen review sections, 39 observations and 100 story assignments. It is evaluator-only. Do not copy it, the audit, any keys, examples or grading code into a participant profile.

## How to read the ledger

R is an audit section, A is a reproduced observation and S is an original assignment. Priority on story rows is a review judgement. The requirement and changed condition come from the frozen kit. Evidence on a story row identifies the historical development record. A test path points to relevant checks, sometimes a register or component test. It does not mean a new human answer was collected. The acceptance column preserves the auditor's next check, including outstanding external work. A retained revision means no distinct code repair was attributed to that story. A probe that showed intended behavior is a control. The original probes are historical and stop on newly rejected inputs. Use the negative regressions on current code.

After the local 4dd0c0d checkpoint the remote added only the audit at [2baebe88908b5e76865142a22934ed27ea178907](https://github.com/hdkhosravian/strategist/commit/2baebe88908b5e76865142a22934ed27ea178907), tree `9cf7f9d14e644362544a95111488a36925e4ca59`. All 39 lines reproduced in a separate baseline checkout and matched [results.txt](../audits/4dd0c0d/results.txt). The pre-repair matrix reproduced 375 passes plus two optional Hermes skips on each standard interpreter, 377 passes on pinned Hermes. The 100 stories matched the plan and the four historic classifications. No benchmark answers or thresholds were revised.

## Repair trail

| Published increment | Evidence |
|---|---|
| [0e9a3ad](https://github.com/hdkhosravian/strategist/commit/0e9a3ad) | Clock reversal no longer restores shared recall. A deletion before acceptance prevents a mocked child call. Lost acknowledgement leaves one uncertain marker. |
| [7e55e21](https://github.com/hdkhosravian/strategist/commit/7e55e21) | [Withdrawal and timing](../test_repair.py) cover shared warnings, sibling pilots, erased experiments, later withdrawal, authoritative revisions and terminal state. |
| [46453ca](https://github.com/hdkhosravian/strategist/commit/46453ca) | [Decision regressions](../test_validity.py) cover unsupported retention, reversals, shared collateral, action summaries, disputes and exposure. Comparative counts retain declared families separately from verified independent families. |
| [058e29b](https://github.com/hdkhosravian/strategist/commit/058e29b) | [Isolation and approval](../test_isolation.py) deny file read, append and socket creation in a harmless subprocess. The reviewer token cannot release a candidate. |
| [71cb13a](https://github.com/hdkhosravian/strategist/commit/71cb13a) | [Recovery](../test_recovery.py) rejects corrupt protection structure and staged installation faults. [Cross-version replay](../phase6.py) caught event reordering in completed receipts missed by a partial turn. Restored input ordering only for v3 digest verification. |
| [9a04001](https://github.com/hdkhosravian/strategist/commit/9a04001) | [Executed comparisons](../test_comparisons.py) include deadline equality, false holds, missing outcomes, interrupted publication, repeated rollback and a separate [local registration](../custody.py). |
| [84d9a81](https://github.com/hdkhosravian/strategist/commit/84d9a81) | [Follow-up regressions](../test_repair.py) reject a receipt after completion, a previously untested combination of pilot inputs and a financial choice based on a physical-only return. |

## Verification and limitations

At the engineering checkpoint `9a04001fc9f5701e1d26fafdf5b68b01d126ca51`, tree `fa2ace5e9e98f2c85f7802e0489e1c7eb2ee169b`, discovery ran 422 tests. Each of Python 3.10.22, 3.11.18, 3.12.14 and 3.13.18 passed 420 and skipped the two optional Hermes integrations. Python 3.14.10 in the clean pinned Hermes checkout passed 422. The handoff and child-result integrations ran there. The run exposed unclosed test connections on newer Python versions, corrected in the follow-up. Run [the complete script](../verify_offline.sh) for the exact current revision. It prints the SHA, tree and counts before returning success. Final revision identity and counts are recorded in the accompanying handoff to avoid a self-referencing commit.

The four overlapping focused runs had 63 tests including one optional skip, then 12, 37 and 22 all passing. All eight Python examples ran. The Node suite passed six checks. The controlled Chromium DOM fixture covered denial, changed selection, expiry and Persian pagination with a simulated extension interface. No device review or account was opened.

The archived ZIP still has SHA-256 `d7ce88c950f5c97944fdbe6f6032a43c5721103c1f3fc6734af7a91b308a60a8`. The pinned Hermes v1.0.4 checkout at `3158e0779add50282a6fa69e16e4eb2a26a9a623` reproduced 20 historical tests, seven reference hashes, 32 replay branches and 100 unrun ratings. K 10, P 26, T 12 and B 52 are historical classifications. All public variants are exposed. A local score or a digest is insufficient evidence of independence.

### Recovery

The disposable launchers exercised d5d3418, a1570d1, 592ff1f, 71119a4 and 4dd0c0d. The last is a same-schema compatibility test. There is no new SQL version. Versioned migrations, turn commits, review receipts and synthetic release have separate interruption tests. The schema 18 rehearsal reopens twice. It checks prepared, partial, completed, cancelled and expired scenarios, the settlement exception, retired source, aggregate descendant, pending forecast, denied grant, veto, sealed board, acknowledged review and 40 reserved credits spent exactly once. Deletion checks remaining rows and foreign keys. A main-only restore cannot recover erased prose or re-enable retired comparisons. Older writers never open upgraded files.

In a local smoke measurement, opening an older main snapshot with 1,000 then 10,000 synthetic dependency markers took about 9 and 65 ms. Case deletion took about 5 ms each. The corresponding protected files measured 286,720 and 2,748,416 bytes. These are single runs with repetitive synthetic rows on one host. They do not establish production latency or compaction safety. Protection grows without automatic pruning.

### What these checks cannot prove

A local coordinator can forge labels, control multiple credentials, omit relationships or replace both files. The process filter assumes trusted imports and supported Linux libseccomp. Synthetic warnings cannot establish measured human cost. Exact redacted quotation and a hold are narrow checks of an adverse term. General reasoning and causal attribution remain unverified. Missing artifacts require abstention and independent recovery of the original trusted checkout. There is no deployable rollback bundle, automatic credential service, authentic external timestamp, unattended monitor or production promotion path. The current three-second simulation budget, input caps and precommit duration check do not provide a general OS resource quota.

See [the phase decisions](../../docs/phase-6.md), [operating guide](../../docs/improvement.md), [recovery decision](../../docs/adr/0012-repair.md) and [protocol](../../docs/improvement-trial.md) before any new work.
