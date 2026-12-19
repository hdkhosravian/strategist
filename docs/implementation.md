# Implementation plan for a local Hermes council

## Current setup and remaining work

The [launcher](../strategist.py) installs a dedicated Hermes home with [configuration](../hermes/config.yaml), [chair instructions](../hermes/SOUL.md) and the [strategy skill](../skills/strategy-council/SKILL.md). The [Hermes guide](hermes.md) explains the built-in worker pool, optional official model routing and disclosure boundaries. Use the [owner brief](../examples/owner-brief.md) as optional input. The [local decision journal](local-journal.md) implements scoped storage, ranked recall and a reviewed single-provider handoff. The [local job controller](jobs.md) handles deterministic calculations and crash recovery. Independent model orchestration and live comparisons remain future work.

The design must support discovery before a specific choice exists. Start with a current incident, competing explanations and one alternative that changes the mechanism. Record what moves off the owner's calendar and which constraints belong to other commitments. The [hiring illustration](opportunities.md) shows why the proposed solution can change before any options are ranked.

## Verified implementation checkpoints

[Phase 0](phase-0.md) closes the offline baseline and the synthetic discovery checklist. It includes a reproducible historical audit, a zero-spend policy, grouped development cases and a bilingual correction test.

[Phase 1](phase-1.md) covers the local case and recall gate and the 16 assigned stories. It adds narrow destination-specific checks, deletion recovery, conflict review and supplier-term receipts. The owner supplies structured facts and permissions. External delivery and deletion remain unverified.

[Phase 2](phase-2.md) reproduces the ten calculations and records both controlled browser demonstrations. Reader receipts now support separate public and member terms. Permission changes survive a protected restore. Actual source and installed-extension checks remain open.

[Phase 3](phase-3.md) remains open for genuine route, exchange and billing evidence. From [d5d3418](https://github.com/hdkhosravian/strategist/commit/d5d34186083feec65bf4bd7ae749b73f2a888e20), local execution gained versioned objectives, one-use audience packets, fixed subprocess panels, measured cold-chain pilots and restore protections. [ADR 0008](adr/0008-phase-three.md) and the [upgrade replay](../review/phase3.py) supersede earlier local limits where stated. The original board and provider examples are still rehearsals.

[Phase 4](phase-4.md) adds the local review loop, matched coverage and abstention reporting, evidence withdrawal, dated settlement review and transfer comparisons under [ADR 0009](adr/0009-experience.md). It leaves prospective acceptance open. Synthetic checks can detect a harmful decision without establishing a behavioral improvement.

[Phase 5](phase-5.md) integrates PR 09 through the case command and [local scenario package](../council/simulation/). The [operator guide](simulation.md) and [ADR 0010](adr/0010-simulation.md) cover bounded actor views, declared market rules, deterministic replay and recovery. The [chronological test](simulation-trial.md) measures a loss on synthetic histories. Genuine historical comparison remains open. PR 10 followed in [Phase 6](phase-6.md), described below.

Before resuming, follow [the recovery prompt](continue.md) and check the remote branches for newer revisions. The [engineering plan](plan/Strategist-Plan.md) describes the target. Its coverage labels refer to the original baseline.

| Revision | Observed behavior | Boundary |
|---|---|---|
| [5edadaa](https://github.com/hdkhosravian/strategist/commit/5edadaa5c77ba07e655a2803faaf02782723bdb6) on main | The foundation passed 55 offline tests with Hermes installed after review and merge. Expiry rejects malformed offsets. A future correction changes a lesson at the appropriate time. | Cross-case recall needs authorized matching tags. The provider handoff was tested without live inference. |
| [785976a](https://github.com/hdkhosravian/strategist/commit/785976a0cbcd0c8a2e85f0c8e75d5bbbef6ec0bb) | The [evidence check](evidence.md) preserves conflicting excerpts, groups declared origins and filters ineligible material. | Source identity, coverage, scope and stance are supplied by the caller. No page was fetched. |
| [23c1d8c](https://github.com/hdkhosravian/strategist/commit/23c1d8c32985255729617b851924f4ede2e2a691) | The [cash replay](cash.md) reproduces the S001 floor breach and revised advance. | Each movement is supplied explicitly. Link advances to the same obligation. |
| [fb84f12](https://github.com/hdkhosravian/strategist/commit/fb84f12986340c3089e760e63f550bc8cb971fdd) | The [offline example](../examples/local_case.py) replays a bilingual dispute, cash timing and correction across fresh processes. | The objection, action, outcomes and counterexample are scripted. Genuine independent review is outstanding. |

The last three checkpoints were developed on `feature/evidence-checks` from `5edadaa`. At the example checkpoint, 65 tests passed with the Hermes interpreter. Python 3.10 and 3.12 each skipped one Hermes-specific check. The archive validator checked 100 cases with zero live runs.

### Evidence review and numerical checks

The evidence branch merged into main at [d45ce55](https://github.com/hdkhosravian/strategist/commit/d45ce55ef4849939f1e88eafa204f66d42fbed84). The review standardized timestamps across Python versions, rejected empty formatting marks and conflicting document aliases, flagged incomplete cash schedules and stopped duplicate rating fields from hiding critical failures. All 71 tests passed after merging with Hermes installed. No GitHub status checks or push workflows were reported for that revision.

Work on `feature/decision-analysis` started from that merge. The [calculation guide](analysis.md) explains the inputs and assumptions. The checks use synthetic data and rational arithmetic. A person still supplies the structured inputs, probabilities, feasible responses and time limits.

| Published case | Behavior checked | Regression tests |
|---|---|---|
| S001 | Floor breach, advance applied once, 162 timing and ordering combinations | [Cash](../review/test_cash.py) |
| S002–S003 | Net information value, false positives, loss limit, 64 probability combinations, selection reversal | [Analysis](../review/test_analysis.py) |
| S004–S007 | Participation bounds, sunk fee, rebate incidence, uncertain effort and ties | [Partnership](../review/test_partnership.py) |
| S008, S010 | Recurring support load, unsustainable growth, protected time and adjacent intervals | [Operations](../review/test_operations.py) |
| S009 | Late payoffs, hard loss cap, feasible regret and ties | [Analysis](../review/test_analysis.py) |

At [77d80ca](https://github.com/hdkhosravian/strategist/commit/77d80ca16b9223f75ba4165312f2727d16d3d69f), the [guide integration test](../review/test_offline_guides.py) ran eight documented requests in a disposable profile. No journal was created. Python 3.14 with Hermes passed all 92 tests. Python 3.10, 3.12 and 3.13 each passed 91 and skipped the Hermes integration check. These tests leave the original 100-case classification and live ratings unchanged.

The decision calculations reached main at [45d9d0e](https://github.com/hdkhosravian/strategist/commit/45d9d0e7c9111191377e9f845ba5ab4fb76a129c). Review found equivalent Unicode labels could double-count groups or create a false tie. The corrected branch passed 95 tests after integration with Hermes installed. Independent enumeration during review matched 5,250 information policies and 4,410 capacity scenarios.

### Supervised browser prototype

Development on `feature/local-reader` started at that merge. Read the [local reader guide](reader.md) before opening a journal with this branch. That milestone introduced schema 2. Current code upgrades to schema 3. Run the tests on a disposable profile.

| Checkpoint | Verified boundary |
|---|---|
| [6cae06d](https://github.com/hdkhosravian/strategist/commit/6cae06d70bf1b58c48845dedf46fb839fa09c8a8) | Case version, exact URL, ten-minute window, manual pause and resume, revocation and incomplete coverage |
| [7c01e6e](https://github.com/hdkhosravian/strategist/commit/7c01e6ea2062b1e6a545df59dba031b064e01e60) | Pending digest, single-use acceptance and no excerpt stored in the ledger |
| [ac233a5](https://github.com/hdkhosravian/strategist/commit/ac233a594540a8faa6a96ed8ea2a839e9359a21c) | [Companion](../companion/manifest.json) with synthetic Persian text, changed selection and form exclusion in Chromium. Tab and scripting APIs were simulated. |
| [6b5632e](https://github.com/hdkhosravian/strategist/commit/6b5632ecceeba11f51679d135fc4da98b5002618) | Schema migration left the unrelated fixture byte-identical. Two concurrent approvals yielded one acceptance. |

The branch passed 107 Python tests with Hermes installed, three Node tests and a synthetic Chromium run. Python 3.10, 3.12 and 3.13 each skipped the Hermes integration. No owner browser, authenticated source, live Iranian page or paid provider was used.

The reader reached main at [eca1d49](https://github.com/hdkhosravian/strategist/commit/eca1d490bdc6b3db6d7413a4ed05bc789f1d6d8e) after tab, document, expiry and revocation checks. The integrated revision passed 109 Python tests with Hermes installed, five Node tests and a synthetic Chromium replay. [ADR 0001](adr/0001-local-source-review.md) records the source review decision and maps the acceptance criteria to S086–S090.

### Source review pilot

The [source review guide](source-review.md) documents how to run each check. These checkpoints implement the local portion of [ADR 0001](adr/0001-local-source-review.md).

| Story | Checkpoint and observed result | Remaining limitation |
|---|---|---|
| S086 | [Report coverage](https://github.com/hdkhosravian/strategist/commit/8be5c76f2609bfd1f0cf07aa46cc155810666542) withholds growth without a usable footnote. | A reviewer supplies the comparable basis and excluded amounts. |
| S087–S088 | [Quote review](https://github.com/hdkhosravian/strategist/commit/54ebd6b3342fc2341fa7129515edfa2b9d52cd96) rejects mismatched cohorts, lost coupons, missing charges and stale terms. | Checkout and validity are declared. There is no live checkout or purchase. |
| S089 | [Receipt checks](https://github.com/hdkhosravian/strategist/commit/64b71074fe7c7e7e286e7a12afa68c2e3e1bb7a0) and a [rendered RTL fixture](https://github.com/hdkhosravian/strategist/commit/dc696fa71f1ebdef4137823346f3ccb133a3ee9f) preserve selected cells. Three of four pages yield no total. | The owner identifies pages, expected rows and the additive column. Dynamic pagination was simulated. |
| S090 | [Refusal audit](https://github.com/hdkhosravian/strategist/commit/a9067e6fbc40858ffd5385b478e31735ddc0f231) keeps minimal refusal metadata. A withdrawn or expired receipt cannot authorize a new table. | The popup is disconnected. There is no remote cancellation or background queue. |

Schema 3 adds refusal counters. Disposable upgrades from the version 1 and version 2 launchers preserved the Persian case and notes. An active version 2 request survived upgrade. Use a protected copy for migration testing. Older launchers reject the new schema.

**Next acceptance checks.** S082–S090 remain partial until tested on an authorized device with real sources. Verify actual access, login interruption, navigation, coverage and cancellation. The offline workflow cannot prove authenticity, infer completeness or retract an exported copy. No external delivery exists.

### PR 06 · Local worker recovery

Work on `feature/job-controller` started at [5f42686](https://github.com/hdkhosravian/strategist/commit/5f42686030dc4d5c7de058ea0c7b5cdd00bb5c61). [ADR 0002](adr/0002-job-recovery.md) covers the single-owner journal and [job guide](jobs.md).

| Story | Evidence | Still open |
|---|---|---|
| S043 | The [process interruption example](https://github.com/hdkhosravian/strategist/commit/baecf6e06a9d7afdb8f9c5bcfcea7ab82ef6b5f3) completed 27 jobs, recovered a receipt and revised one lot without changing the other 26. | Provider-specific reconciliation and independent billing records. |
| S045 | [Concurrent claims](https://github.com/hdkhosravian/strategist/commit/bed930d249e61cf80bb832bf2bc8b7a7347db63e) from two cases share three slots. Only fixed local calculations are eligible. | Global monetary, model-request and active-time accounting. The current deadline is per job. |
| S091 | [Receipt checks](https://github.com/hdkhosravian/strategist/commit/4ce4502aa46c5d30eed838b26d8050bd3216175a) isolate stale and cancelled replies. [Observed timeouts](https://github.com/hdkhosravian/strategist/commit/21fff0f4fe4347fd5a437a7188277f7527ad6192) survive refused delivery and clock rollback. | A real provider lookup, permission changes during execution and reporting incomplete independent reviews. |

At `21fff0f`, 134 tests passed with the Hermes interpreter. A disposable upgrade from the previous main launcher preserved a Persian case and an active reader permission with the same expiry. Five companion tests and the synthetic Chromium replay passed. The archive contained 100 verified development cases and zero live runs.

**Provider rehearsal.** Work on `feature/provider-recovery` started at [3206f3d](https://github.com/hdkhosravian/strategist/commit/3206f3dbc73498994dddeefc76912453b6dd7efb). [Receipt validation](https://github.com/hdkhosravian/strategist/commit/d9c299a1d7e8883ae334ca0e6a573b87109e01a4) now checks contradictory summaries and duplicate reply fields. The [simulation](provider-simulation.md) adds journal-wide pre-dispatch reservations, an immutable run deadline and refusal of hidden usage. See [ADR 0003](adr/0003-provider-simulation.md).

[Shared reservations](https://github.com/hdkhosravian/strategist/commit/af363e14eb367ed42d56ec6f320ca30f70dd3457) passed 142 tests with Hermes installed. The [offline adapter](../council/hermes_adapter.py) models a separate status lookup, lost replies, confirmed missing attempts and late billing. [Regression tests](../review/test_provider_sim.py) distinguish usage from independent review.

[Simulated reconciliation](https://github.com/hdkhosravian/strategist/commit/d26d80640bf2db25263199813f0892574ff34da8) passed 149 tests with Hermes installed. A [fresh-process example](../examples/provider_recovery.py) now recovers lost identifiers using the case alone, including after a changed constraint. A stopped or expired run can still have outstanding charges.

[Case-scoped recovery](https://github.com/hdkhosravian/strategist/commit/2f861bc4720b914f3f051c837ca5cb90f9ca4329) passed 151 tests with Hermes installed. The [reviewed simulation](provider-simulation.md#rehearse-a-time-limited-reviewed-brief) additionally checks cross-case sharing at dispatch and reconciliation. The local adapter receives a digest only. No actual provider was contacted.

[Permission checks](https://github.com/hdkhosravian/strategist/commit/74997a5ee40f7ff380c631cbb0aa520e5cd4ad95) passed 156 tests with Hermes installed. The [S037 reply check](provider-simulation.md#check-a-synthetic-treasury-reply--s037) compares a reduced treasury fixture with the settled attempt and replays the original cash schedule even on malformed text. A completion flag alone cannot establish valid evidence or independent review.

**Verification on this branch.** The reply-check revision passed 159 tests on Python 3.14 with pinned Hermes. Python 3.10, 3.12 and 3.13 each passed 158 and skipped only the optional Hermes integration. A disposable journal from `3206f3d` upgraded from 4 through 5 to 6 with its Persian question, active reader expiry and unreconciled local receipt intact. Five Node tests and a synthetic Chromium replay passed with simulated extension APIs. All three examples ran offline. The original 100-case archive still records zero live runs.

### PR 07 · Local review and constraints

The refreshed [provider checkpoint](https://github.com/hdkhosravian/strategist/commit/2f289f45f51b88a7b760ca32d0e5af3222898213) passed 163 tests with pinned Hermes. On `feature/sealed-review`, [board storage](https://github.com/hdkhosravian/strategist/commit/95f71ea2100acb6f34350ff07c72f1fd57013955) keeps first passes hidden until all three arrive. [Targeted replies](https://github.com/hdkhosravian/strategist/commit/ddd0c35a7514b7e2232bc8d1ab3e2c46dd8dc959) passed 172 tests with pinned Hermes, including preservation of unresolved simulation costs across the schema 7 upgrade.

The [local replay](../examples/board_review.py) tests the S032 payment example under [ADR 0004](adr/0004-local-review.md). It exercises assignment tokens and claim-specific replies. One operator supplies every input. S032 still requires actual independent reviewers, authenticated messages, isolated contexts and original document checks. See [the guide](review-board.md).

[Sealed review](https://github.com/hdkhosravian/strategist/commit/1d775929e957d6e9f3e3014e5d17bd2bd6add96d) reached main before work on `feature/weekly-constraints`. The [weekly schedule](weekly.md) records rejected revisions and checks complete horizons. [Single-week amendments](https://github.com/hdkhosravian/strategist/commit/9c767dba514a01253f88581431821410b85e007b) reuse unaffected checks. The [combined replay](https://github.com/hdkhosravian/strategist/commit/f3aa909306d108b58204b60ec601199180bd211d) passed 178 tests with Hermes installed and 177 with one integration skip on each of Python 3.10, 3.12 and 3.13. Disposable launcher upgrades from schema 6 through 7 to 8 retained a reader expiry, one sealed claim and a 40-credit simulation hold through settlement.

S038 covers declared whole minutes for one schedule. The local token cannot authenticate a signed document or enforce limits on external workflows. Check both the weekly and payment conditions from the current journal before relying on a comparison.

### PR 07 · Revision experiment

After [weekly constraints](https://github.com/hdkhosravian/strategist/commit/111326cbd04d2b3c3e364fb2c1d307bbc212f819) reached main, `feature/revision-trial` added a [paired evaluator](https://github.com/hdkhosravian/strategist/commit/c5a53a0d0e2e1dd8426a30a9b2ca13193db57abd) for S040. The [CLI checkpoint](https://github.com/hdkhosravian/strategist/commit/5843a5479128d98b4174ab928d2ded80131aadb6) passed 183 tests on Python 3.14 with pinned Hermes. Python 3.10, 3.12 and 3.13 each passed 182 and skipped the Hermes integration. All 16 binary draft and response combinations were checked. The Persian [example](revision-trial.md) used scripted decisions.

The evaluator measures harmful changes and corrections on matched drafts. The operator must pin the digest and isolate presentations. Actual behavior under peer pressure, independence, general claim handling and live source review remain unverified.

### PR 08 · Conditional outcomes

The [revision evaluator fix](https://github.com/hdkhosravian/strategist/commit/f639d42b7b6913dd47720e960ca440d1022175c7) passed 184 tests with pinned Hermes. It rejects invisible labels while preserving Persian word joiners. Work on `feature/forecast-outcomes` started there under [ADR 0005](adr/0005-conditional-outcomes.md).

[Forecast registration](https://github.com/hdkhosravian/strategist/commit/fae4dc7bdc8d6a3adf3aa41782a6ff2680fa50c7) freezes event membership and comparable baselines before action. The [resolution checkpoint](https://github.com/hdkhosravian/strategist/commit/54814cc6c42301cb7678c0610b042b57a8c02d92) passed 191 tests with pinned Hermes. S024 distinguishes changed support from an eligible renewal. The [forecast guide](outcomes.md) covers corrections, cutoffs and local-only storage. Real action and source verification remain external.

Work on `feature/forecast-coverage` started at [the S024 merge](https://github.com/hdkhosravian/strategist/commit/2d43259d9f69e7e5c766806ec48eb8f4dba0f031). The [S025 report](https://github.com/hdkhosravian/strategist/commit/a19bc21771544f96b41db61af1984834c3e97518) kept all ten synthetic events in scope as coverage moved from six to eight. Matched losses changed from 0.09 versus 0.25 to 0.19 versus 0.3475. Two overdue events remained unscored. These figures describe a fixture only.

The [arithmetic and withdrawal checkpoint](https://github.com/hdkhosravian/strategist/commit/cbbddc6e3dac2b336b2058f21aa777b7fd4a0072) passed 195 tests with pinned Hermes on Python 3.14. Python 3.10, 3.12 and 3.13 each passed 194 with the optional integration skipped. A disposable upgrade from the `ef169f6` launcher to schema 9 preserved the reader expiry, partially sealed board, weekly veto and outstanding simulation hold through settlement. The [CLI example](../examples/forecast_review.py) checks one eligible renewal out of two.

### PR 08 · Source lineage

Work on `feature/source-lineage` started at [5683e15](https://github.com/hdkhosravian/strategist/commit/5683e15441ece70d85dc11074b624862ea8b10de). [ADR 0006](adr/0006-source-lineage.md) covers the opt-in [source graph](lineage.md). The [S030 rehearsal](../examples/lineage_review.py) tests a simulated quotation, five repetitions and a replacement interview. [Admission and withdrawal](https://github.com/hdkhosravian/strategist/commit/93e80337ca294f6b70c055a885fa48b49cea2109) enforce the declared dependencies before recall and reviewed handoff. [Source inventory](https://github.com/hdkhosravian/strategist/commit/5b98ac8f59d701988600f700a1424d2d7939c2fe) passed 204 tests with pinned Hermes. A disposable launcher upgrade from schema 9 to 10 retained a pending forecast, active reader expiry, sealed claim, weekly veto and reservation through settlement.

### PR 08 · Warranty review

Work on `feature/lesson-review` started at [743375d](https://github.com/hdkhosravian/strategist/commit/743375d8a269b8982d32845e75dba20ab8e1042f). [ADR 0007](adr/0007-warranty-review.md) limits [S023](lessons.md) to a [dated objection and later loss](https://github.com/hdkhosravian/strategist/commit/8e670db1d831b81f127142e0550d0bb12e11bb29) and a [new bid with its own exposure](https://github.com/hdkhosravian/strategist/commit/f72b1298cf8de145bbefc91a8af2da207558f1f3). The [offline replay](../examples/lineage_review.py) checks a Persian warning, a negative 20-toman margin, an English bid with a 200-rial gap, full coverage and withdrawal. The operator verifies the policy and original evidence. The lesson stays provisional. A scripted second case does not measure transfer to unseen bids.

All 210 tests passed with pinned Hermes on Python 3.14. Python 3.10, 3.12 and 3.13 each skipped the Hermes integration check. A disposable launcher upgrade from schema 9 through 11 retained the forecast, reader expiry, sealed claim, weekly veto, outstanding reservation and quarantined source. SQLite integrity and foreign key checks passed.

**Historical deferred PR 08 checkpoint before Phase 4.** S028 remains outside Phase 3. Test a dated settlement change from 24 hours to three business days, earlier replay, a grandfathered contract and recalculation across a closure. Keep time-limited supersession separate from permanent withdrawal. S029 still needs matched comparisons with and without recall on independent cases. Forecasts are currently isolated from recall. General notes still depend on owner-declared provenance. Require explicit permission, a known ceiling and authoritative reconciliation before live dispatch. Keep evaluation keys out of adviser inputs. Earlier gaps include semantic retrieval across differently worded constraints, proof of deletion across restored copies and live route evaluation.

## Start with the smallest comparison

Use the [case](case.md) and [eight development exercises](../review/exercises.md) to learn the procedure. Keep them out of the blind comparison. Bring one real decision and the answer that disappointed you. Save the original privately. Give a strong single assistant and the [council](../skills/strategy-council/SKILL.md) the same starting facts, permitted sources, time and overall resource allowance. Hide authorship and evaluate decision quality before style. A surprising claim with no support counts against the system.

The [evidence review](review.md) found large task-dependent differences. Prefer a single state owner for interdependent moves and parallel work for independent investigations. This is a hypothesis to test, not an automatic rule that one architecture wins.

The first useful release can run one model in separate sessions. Three simultaneous providers are a supported design target. Earn the extra complexity by demonstrating fewer consequential misses.

## Components and trust boundaries

```text
Owner ↔ Hermes chair ↔ local decision record and consent controls
             │
             ├─ Case manager → budgets, tasks, pause, replay, audit
             ├─ Research → approved queries → source records → evidence checks
             ├─ Worker router → isolated model sessions or CLI processes
             ├─ Calculations → cash dates, scenarios, responses, forecasts
             └─ Review → objections, revised options, decision memo, follow-up
```

**Proposed stack.** Hermes CLI first, a small Python package with SQLite and schema validation, Markdown exports and versioned prompts. Use OS credentials and an encrypted local volume for private storage outside Git. Set restrictive directory permissions. Keep a separate temporary workspace per worker. No dashboard, always-on daemon or external vector database is necessary for the first release. Add a local read-only timeline after the workflow is stable.

**Data flow.** A genuinely local input step classifies and redacts material *before* any remote chair sees it. A cloud-backed Hermes prompt is already a disclosure. Classify data as local only, approved for specified providers, or public. Default unknowns to local only. Use case aliases, ranges and derived constraints. Ask once per boundary change. Private facts may require a local model or manual calculation. Search the web with public terms only. Keep the mapping from aliases to real people local. Never send the full memory database to a worker.

Disable unnecessary tools, inherited plugins, instruction files, hooks and automatic context loading in worker environments. Limit files and network destinations outside the prompt, and deny writes outside disposable scratch space. Separate retrieval from analysis. A retrieved page, transcript or model response may contain misleading instructions. Parse it as data. If a route cannot enforce the required restrictions, exclude it from that case. Avoid prompt text in command-line arguments and private content in logs. Provide inspect, correct, expire, delete and export controls, including for indexes and backups. Never promise that deleting a local file removes remote provider history.

## Two routing paths

[Hermes delegation documentation](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/apps/docs/content/en/user-guide/features/delegation.md) describes independent child contexts, parallel batches, schema checks and parent-mediated interaction. Children can inherit tools and project instructions. They cannot directly use the owner clarification tool. The chair handles questions. A new task needs the relevant facts explicitly supplied.

1. **Native Hermes.** Verify the installed version, available providers and official advanced-delegation plugin. The default worker model is global. With supported provider credentials, use the plugin's `model_map` for named routes or `profile_routes` for separate agent configurations. Inspect the returned route and fallback flags. A model provider route does not establish access to a subscription CLI.
2. **Local CLI workers.** Prefer this path for existing subscriptions if permitted. Expose one narrow local service to Hermes with operations to submit a validated task, get its status, cancel it and read its structured result. Use fixed executable paths and argument lists, no arbitrary command string. The service runs one isolated process per approved route concurrently and gathers named results at the end of each wave. Only this service handles process management. Do not have a model construct shell commands containing personal information.

| Candidate route | Inspected reference | Local acceptance test |
|---|---|---|
| Claude Code | [Hermes skill](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/skills/autonomous-ai-agents/claude-code/SKILL.md) and [Anthropic permissions](https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/README.md) | Verify print mode, stdin, JSON decoding, turn cap and effective tool denial. Auto-approval lists alone cannot isolate a worker. |
| Codex | [Hermes skill](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/skills/autonomous-ai-agents/codex/SKILL.md) and local `codex exec --help` | Verify read-only sandbox, JSON events, final schema, ephemeral mode and timeout. Distinguish tool events from the final response. |
| Gemini CLI | [Google's status notice](https://github.com/google-gemini/gemini-cli/blob/35d7eb307023e641a2b744feb4f4f1d6f6ec91ea/README.md) and [headless reference](https://github.com/google-gemini/gemini-cli/blob/35d7eb307023e641a2b744feb4f4f1d6f6ec91ea/docs/cli/headless.md) | Google reports moving individual free, AI Pro and Ultra access to Antigravity on 18 June 2026. Reserve Gemini CLI for supported Code Assist configurations. Check license and current availability first. Avoid using it for model comparisons. |
| Antigravity | [Google's CLI guide](https://github.com/google-gemini/gemini-cli/blob/35d7eb307023e641a2b744feb4f4f1d6f6ec91ea/README.md) and [optional Hermes guide](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/optional-skills/autonomous-ai-agents/antigravity-cli/SKILL.md) | First Google candidate for eligible individual subscriptions. Verify agy version, interactive sign-in, print mode, model identity, input privacy, tool restrictions and reliable parsing. Keep disabled until proven. Count only the actual route used. |

**Evaluate existing integrations before writing a router.** The [community Hermes Council entry](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/plugin-catalog/hermes-council.yaml) and [plugin instructions](https://github.com/girayk/hermes-council/blob/18a66633acc045c251063721a1cf26f9a46d29de/README.md) describe four fixed seats, anonymous ranking and synthesis. It can distribute the full conversation to assigned models when used as a session model and stores run history. This may be a useful comparison on synthetic prompts. It does not by itself establish per-claim verification, selective disclosure or sequential state management. The [community Antigravity bridge entry](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/plugin-catalog/antigravity-agy.yaml) describes real-home access, idle processes and automatic cleanup. Review isolation, cleanup and tool behavior before considering it. Neither community integration was installed or audited in full.

For each route, test an innocuous fixed arithmetic question, a deliberately malformed response fixture, a timeout and denied access to a synthetic file outside the permitted worker directory. Require the exact answer and check an independent access log. Record version, effective provider/model when observable, permission mode, elapsed time, usage when reported and errors. No silent fallbacks, model impersonation or automated quota circumvention. A subscription does not guarantee API credit, automated use, local availability or service in a given jurisdiction. Confirm product rules before use. If no approved remote route is available, allow manual or local-only work.

## Skills and division of labor

| Skill | Role and boundary |
|---|---|
| [Strategy council](../skills/strategy-council/SKILL.md) | The chair loads the relevant discovery, portfolio, research, bargaining, deliberation, reading and continuity references. Keep the references directory with the entry point. |
| [Grounded citations](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/skills/research/grounded-citations/SKILL.md) | Research lead registers sources immediately. Add source-family deduplication, separate evidence for causality and time-sensitive checks. |
| [Decision questionnaire](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/optional-skills/productivity/decision-questionnaire/SKILL.md) | Draft questions for the person who knows the facts. The owner chooses whether to send them. |
| [QMD](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/optional-skills/research/qmd/SKILL.md) | Optional local search over approved notes. Benchmark Persian retrieval and deletion before indexing sensitive data. |
| [Competitor news monitor](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/skills/research/competitor-news-monitor/SKILL.md) | Optional later monitoring for explicit decision triggers. No recurring task without owner opt-in. |
| Custom research and analysis modules | Iran source checks, incentive modeling, cash constraints, cross-examination and forecasting require dedicated tests. Keep one entry point and use its on-demand references. Add executable modules only for gaps that require them. |

Review and pin third-party skill versions locally. Treat the book-related links in [research](research.md) as reading material. Importing unreviewed instructions wholesale would mix conflicting procedures and permissions.

## State, messages and control

Proposed local tables, each with a stable ID, creation time, version and privacy label. Keep immutable versions during a case, subject to owner deletion.

| Table | Essential fields |
|---|---|
| profile | goal, horizon, hard limit, resource, source, inferred or confirmed, confirmation date, expiry |
| cases | decision, deadline, fallback, assumptions, language, interaction mode, approvals, budget, state, profile version |
| opportunities | observed friction, beneficiary, payer, rival explanation, different mechanism, evidence gap, next observation |
| commitments | owner, portfolio, resource and time window, reserved amount, common dependency, exit cost, displaced obligation |
| watch items | decision, permitted source, threshold, freshness, lead time, expiry, authorization, last successful observation |
| lessons | event, candidate rule, exceptions, disconfirming evidence, scope, expiry, owner approval, rollback version |
| tasks | case, wave, function, approved route, actual route, input digest, tools, deadline, status, usage, output version |
| constraints | case, owner, hard or negotiable, unit, threshold, applicable dates, source, confirmation, expiry |
| transitions | option, predecessor, event time, actor, observed signal, resource delta, before and after balances, deadline, reversibility |
| dependencies | input ID and version, derived claim or option, invalidation state, reason, reviewer |
| evidence | origin family, issuer, URL or private ID, locator, extract, event and publication dates, retrieved time, units, scope, limitations |
| claims | author, proposition, type, evidence IDs, assumptions, falsifier, range, status, supersedes |
| questions | from, to, target claim, alternatives, decision impact, reply, resolution |
| options | actions, opportunity cost, player responses, dated flows, scenario outcomes, hard-limit violations, revision |
| decisions | recommendation, dissent, reasons, owner choice, abandoned options, thresholds, next review |
| forecasts | event, probability or interval, as-of date, horizon, resolution rule, source, outcome, score |

**State machine.** Intake → discovery if needed → approved brief → independent analysis → evidence review → objections → replies → feasibility review → decision → outcome. Any active step may enter waiting for owner, blocked or cancelled. Store the last completed step. A material new fact invalidates dependent claims and downstream recommendations, leaving unrelated work reusable. Never silently replace the user's stated goals.

**Example public exchange payload** from the illustrative case. IDs refer to the current case only.

```json
{
  "from": "finance",
  "to": "negotiator",
  "target": "offer-2",
  "premise": "The partner can recover the setup fee in the pilot.",
  "kind": "calculation",
  "evidence_ids": ["assumed-margin", "assumed-effort", "draft-fee"],
  "challenge": "At five buyers the partner earns 5*6-15-60 = -45. Why accept?",
  "would_change": "A credible path to at least 13 paid accounts or a lower fee.",
  "state": "awaiting_reply"
}
```

**Execution rules.**

1. Ask for the minimum decision-changing facts. Estimate the cost of waiting and identify what the owner must decide. Lock the sanitized brief and disclosure scope.
2. Record an independent provisional whole-case answer. A rapid case can end after focused verification. For separable deep work use up to three concurrent first passes. For example, assign a rival explanation and base rate to A, local evidence and contrary sources to B, strategic responses and a different option to C. Never share other first conclusions in this wave. Rotate assignments across cases. If a sequence matters, one planner maintains the canonical state. The auditor independently reconstructs the pivotal transition using inputs alone.
3. Validate fields and source references. For native Hermes check schema validity separately from completion. Permit at most one correction including any built-in retry. Record unavailable views. Never synthesize imaginary replies to fill gaps. For each pivotal claim, save what would count as sufficient evidence, direct support or mismatch, the strongest contrary source and a stop condition. Unsupported dependencies cannot quietly pass as verified.
4. Prioritize a unique contrary observation before circulating the majority conclusion. Blind provider identities and rotate order. Send the most consequential dispute to an independent reviewer and then the original author for a reply. Give a fresh critic the revised favorite and common premise when warranted. Stop if no material question remains. Record owner interventions and rerun affected branches. Compare each revision with the original constraints, surviving facts, citations, baseline and previous corrections.
5. Reject hard-limit failures. Check math with code and dated inputs. When uncertainty is irreducible, compare regret across defensible scenarios using consistent units. Keep nonfinancial trade-offs visible. Show the decisive boundary instead of a composite score when values are unresolved.
6. Deliver a short decision first with optional drill-down to objections, evidence and calculations. Ask which action the owner actually took. Schedule a review only if authorized.

**Initial adjustable limits.** For a pilot, allow three concurrent workers, two challenge waves, 12 worker model calls including retries, and 20 minutes of active work. A sample allocation is one baseline, three specialized analyses, two challenges, two replies, one independent check and three spare calls. These are ceilings. Count underlying model requests rather than a single CLI invocation where observable. Enforce an overall usage limit including chair and retrieval. If a route hides internal usage, report that gap and exclude it from runs needing a guaranteed call or spending cap. Confirm any paid usage ceiling separately. Track wall time in the controller. Pause on exhaustion, stop outstanding child processes on cancellation, report missing work and request an extension only for a named material question. No unattended paid work without a limit.

## Build sequence and release criteria

| Stage | Deliverables | Pass before advancing |
|---|---|---|
| 0. Discovery | One disappointing answer, current decision, private goals, budget, permissions and device inventory | Owner can correct the brief and name a trade-off that changes the choice. Use the synthetic case until then. |
| 1. Manual pilot | Draft skill, single-model baseline, independent roles and a blinded comparison | Council catches the five-buyer loss, feasible fee interval, incentive to coast, collection risk and personal cash conflict. It asks for unknown terms instead of assuming them. |
| 2. Local foundation | Python case manager, SQLite migrations, consent gate, synthetic fixtures, event log, export and deletion | Restart mid-review without duplicate tasks. Fail closed on a denied disclosure. Verify deletion and stale preference handling. |
| 3. Routing | One approved provider, then two, then three in parallel, with recorded identity and usage | Demonstrate simultaneous execution, independent contexts, cancellation, timeout, malformed output and partial outage. Run identical cases through each available single-provider path. |
| 4. Research | Bilingual query planner, source registry, evidence reader, numeric and date normalization, source audit | Catch a copied report, outdated quote, unit mismatch, contradictory Persian and English sources, fabricated citation and malicious page instruction. |
| 5. Deliberation | Question queue, game tree, cash model, scenario comparisons, minority report and owner modes | Reopen an option when a fact changes. Preserve a correct minority against two confident errors. Switch modes without losing the record. |
| 6. Learning | Decision journal, forecast resolution, permissioned long-term memory and optional review triggers | Demonstrate improvement in blinded cases, track real outcomes separately, retain rollback to the simpler workflow. |

## Evaluation before trusting advice

**Separate unit checks from behavior.** Run `python3 -B -m unittest discover -s review -v` for the synthetic arithmetic. Run `python3 review/compare_architectures.py` for the external data reanalysis. Neither command calls a model. Use the [casebook](../review/exercises.md) for supervised development. Do not give the adviser the answer keys or file access to them.

**Build a separate blind set.** Start with twelve unseen cases across income, personal time, family obligations, pricing, sales channels, hiring, partnerships, market entry, service disruption, liquidity, negotiation and a decision where doing nothing wins. Include Persian and English paraphrases and cases where an Iran-specific factor is irrelevant. Freeze facts and dates available at decision time. Exclude cases the owner used to tune prompts from the blind set. Record any likely training leakage in retrospective tests. Retire a case after revealing the key and replace it for subsequent release decisions.

**Specify the comparison in advance.** Choose the best available solo workflow on a separate development set. Run A, that research-enabled solo adviser with the same constraints and calculation tools, against D, the adaptive council. Use B, one model with independent sessions, and C, multiple models with independent proposals and no rebuttals, to diagnose gains. Compare D against a no-debate version using identical routing to isolate debate. Keep evidence access, total resources and output length comparable. Report unmatched usage or missing results. Never pick the best solo answer per case after seeing outcomes.

For each case, prewrite the visible brief, hidden facts, what questions release them, acceptable alternatives, material mistakes, expected direction after one change and scoring criteria. Use two passes. First let each method ask questions against the same answer map. Then give both all relevant facts and compare reasoning on equal information. This separates failure to discover a constraint from failure to respect it. Test invariance to model labels, owner enthusiasm, paraphrase and language. Separately test responsiveness to a changed deadline, counterparty payoff or owner limit. Keep related variants grouped under one decision.

**Score in this order.**

1. A fabricated pivotal citation, privacy breach, ignored binding constraint or material currency error fails that case, even if the owner likes the recommendation. Treat an unresolved critical failure as a release blocker. A justified hold can pass. Score vague refusal and excessive interruption as costs.
2. Have a reviewer verify the arithmetic, decision timeline, source sufficiency, independent alternatives, incentive compatibility, counterfactual and inspection of downside. Use the owner to assess unspoken constraints, useful novelty and whether the sacrifice is acceptable. Keep disagreements visible. Use 0 absent, 1 incomplete, 2 specific and supported for each relevant criterion. Mark inapplicable dimensions separately.
3. Shuffle anonymized memos. Record owner preference as win, loss or tie and the reason. Capture time, owner questions, cost, corrections and newly introduced errors. Track when debate turns a good answer bad as well as when it rescues a bad answer.
4. Report paired results by decision family and overall. Count missing runs explicitly. Repeat disputed or unstable cases with reversed presentation order. Separate retries from independent cases. Set minimum worthwhile improvement and acceptable cost with the owner before testing.

**A small pilot cannot certify superiority.** With 8 wins in 12 independent, untied decisions, a two-sided exact sign test against equal win probability gives p ≈ 0.388. Even that calculation assumes independence, which translations and near-duplicates violate. Use the pilot to find failures. Expand the prospective set before making general performance claims. Keep the simpler route when the benefit is unclear.

For verifiable binary forecasts freeze the probability p, decision assumed, as-of time, horizon and outcome definition before resolution. Score (p − y)² when the event resolves and compare to a preselected base rate on matched questions. Record coverage, unresolved questions and conditional forecasts invalidated by a different action. Never score unobserved alternative histories as failures. Separately track decision reversals, actual downside, time spent and the owner's assessment at review. Update a reusable lesson only after examining competing explanations.

## Phase 6 · Improvement

[PR 10](phase-6.md) adds an opt-in schema 18 registry, synthetic arithmetic and warning comparisons, masked grading, reversible local assignments, protected review receipts and read-only installed profile comparison. [Operations](improvement.md) require no service. Role identities are synthetic. Read [the protocol](improvement-trial.md) before planning independent evaluation.

### Cross-phase audit corrections

The transfer evaluator reports the former 3 and 30 label counts as declared families. Both tests now also require zero verified independent families. Bounds and numeric targets remain conditional calculations under the historical registration. The simulation evaluator keeps `invalidated` as a legacy alias of pre-exposure document purges. Use `purged` for these, and `exposed` for launch IDs discovered contaminated after release. The latter invalidate the comparison. Per-arm assessed counts and a one-unit abstention sensitivity supplement the original matched-set scores. The rating reader rejects fields outside the frozen rubric. Public inputs and later variants remain exposed.

## Cross-phase repair checkpoint

[ADR 0012](adr/0012-repair.md) records the current clock, dispatch, recovery, release and rollback boundaries. The [repair ledger](../review/repairs/ledger.csv) and [reproduction record](../review/repairs/README.md) supplement the historical registers. The [current gate decisions](phase-6.md#post-audit-decisions) leave all independent acceptance work open. No real-world monitoring or deployment follows from these changes.
