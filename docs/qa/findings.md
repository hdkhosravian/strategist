# QA findings

Verdicts: OK · OK-limit · Fixed · Gap · Defect.

## Step 0 · Baseline

- macOS, Python 3.12.11, default `TMPDIR`: 426 tests, 2 failures, 42 errors, 2 skips. 16 errors were `Linked profile directory`, caused by the `/var` → `/private/var` symlink in the default temporary directory. This is correct launcher behaviour.
- macOS, resolved `TMPDIR`: 2 failures, 24 errors, 2 skips. All remaining failures load `libseccomp.so.2`, which is Linux-only by design (ADR 0012).
- Linux container `python:3.12-slim` (aarch64, bundled `libseccomp.so.2.6.0`): 426 tests, OK, 2 skips (Hermes parser checks). Command: `docker run --rm -v "$PWD":/src:ro python:3.12-slim sh -c "cp -r /src /w && cd /w && python -B -m unittest discover -s review"`.

## Stories

| Story | Class | Phase | Verdict | Notes |
|---|---|---|---|---|
| S001 | K | 2 | OK | `op:cash` → `council/cash.py`. Low 345, shortfall 5 (rials ×10), split receivable gives 355. Obligation totals make a double-counted advance raise. `test_cash.test_s001_*`. |
| S002 | K | 2 | OK | `op:information`. Hand check: now 12, P(+) .44, posterior 8/11, gross 31.2, net 15.2; delay 10 gives 9.2 and `now`. Loss limit blocks with explicit `blocked`. |
| S003 | K | 2 | OK | `op:compare_rates`. Pooled +38, standardized −10, `reversal:true`, `causality_established:false` always. |
| S004 | K | 2 | OK | `op:partnership`. Fee bounds 10–15 at five seats; 28/9 and `interval_exists:false` at four. |
| S005 | K | 2 | OK | Effort 3 vs coast 6; rebate 4 makes effort 7. |
| S006 | K | 2 | OK | Owner −2 under fee 12 + rebate 4; fee 16 gives owner 2, partner 3 vs 2. |
| S007 | K | 2 | OK | Partner 1.8 < 2, owner −30, `decline`; .90 gives `resolve_tie`. `owner_pays` sign inversion checked. |
| S008 | K | 2 | OK | `op:capacity`. 5,3,2,1,1,1 → 13; support 1 gives 15 in four months. |
| S009 | K | 2 | OK | `op:regret`. Regrets 80/42/90 → stage; late signal applies late payoffs; cap 50 excludes full. |
| S010 | K | 2 | OK | `op:calendar`. Half-open overlap. `plan_conflicts` indices span required then protected, as documented in `docs/analysis.md`. |
| S011 | P | 1 | OK | Bitemporal view selects latest revision with `valid_from ≤ effective`; default `valid_from` is now, so a June revision leaves May intact. Retroactive corrections need an explicit `valid_from`. |
| S012 | B | 1 | OK | `continuity` household grant: unknown guarantee asks, false separates, true reopens; expiry ends grant; body never leaks. |
| S013 | B | 1 | OK | Calendar grant matches by interval not keywords; Persian answer; optional attendance points to recording; correction invalidates. |
| S014 | B | 1 | OK-limit | Deletion inventory with `external_pending`; restore with current `revocations.sqlite3` keeps notes absent; stale or missing protection blocks open. Only logical database deletion is proven. |
| S015 | B | 1 | OK | `known_at` replay keeps 30 days; `valid_at` retrospective shows 90 days effective 2 March. |
| S016 | P | 1 | OK | Belief stays a belief kind; contrary observation recalled alongside. |
| S017 | B | 1 | OK | Public grant releases one field to the named recipient only; revision kills the grant, also after restore; access log carries no private text. |
| S018 | B | 1 | OK | Stale write rejected in both arrival orders; `ask_owner` with branches [50,110]; protective 50; scoped proposals applied by scope. |
| S019 | P | 1 | OK | Untagged history stays out of recall; only approved cash-freeze dates return. |
| S020 | B | 6 | OK-limit | `improvement` deadline grant: one receipt, `late` and real `seconds_left`, `remedy` after lock, bounded attempts, expiry, `action_authorized:false`. Delivery is local only. |
| S021 | P | 4 | OK | `experience debrief`: success with skipped supply check yields `retain_supply_check` and `compare_competitor_timing`; `causal_effect` and `council_credit` null; `promotion:false`. |
| S022 | B | 4 | OK | `experience handoffs`: denominator below opportunities gives `unknown`; one vendor gives `shared_vendor`; `independent_causes` null; candidate lesson needs controls and is withdrawn with its parent. |
| S023 | B | 4 | OK-limit | `lesson review/check/coverage`: objection must predate invoice; `insured:true` alone rejected; verified policy covers 200; deductible 50 and limit 140 leave 50. No prospective evaluation on unseen bids (ledger Partial). |
| S024 | B | 4 | OK | Wrong action makes forecast `inapplicable` with null loss; correction gives .09 vs baseline .25; `known_at` replay reproduces earlier state; post-outcome correction rejected. |
| S025 | B | 4 | OK | Coverage 0.6 with 4 pending; paired .09/.25 on six; hand check of eight gives .19/.3475; overdue and late reports counted separately; selective event lists rejected. |
| S026 | P | 4 | OK | Assigned ≠ executed yields `audit_delivery_and_exposure`; stalled region yields `inspect_regional_dependencies`. |
| S027 | B | 4 | OK | `experience extraction`: stores only `missed-footnote` code, never document or excerpt; clean HTML table skips the footnote check. |
| S028 | B | 4 | OK | `settlement plan/notice/review`: three business days replace 24 h, grandfathered contracts keep 24 h, generic lessons suspended, historical replay kept. |
| S029 | B | 4 | OK-limit | `experience transfer`: copy cost 9 > gain 8 gives `copy_too_costly`; vivid episode arm holds (harm), scoped arm considers; cheaper copying flips scoped to hold. Descriptive only; no matched replay across unseen cases (ledger Partial). |
| S030 | B | 4 | OK | Synthetic root quarantines all seven descendants including mixed-ancestry claim; fabricated text never stored; real replacement needs fresh registration and consent. |
| S031 | P | 3 | OK | `SKILL.md` withholds the owner's preferred conclusion; `deliberation.md` flags a shared preferred narrative. |
| S032 | T | 3 | Gap | `panel payment`: three sealed subprocesses, targeted objection and reconstruction, gap 10 days, copy collapsed to one family, other-buyer amendment excluded. Independent reviewers remain a live gate. |
| S033 | T | 3 | Gap | `panel ledger`: profit 24 in either order, `senior` label rejected, period mismatch unresolved. Live independence open. |
| S034 | P | 3 | OK | `evidence` counts one origin family once; `evidence.md` traces syndication to origin. |
| S035 | T | 3 | Gap | `panel service`: paths [6,12] until notice is exercised, then [6]. Live exchange open. |
| S036 | T | 3 | Gap | `panel equipment`: rental chosen only with service and no ownership requirement. Live exchange open. |
| S037 | P | 3 | OK | `provider_sim check_reply` quarantines malformed reply while the local cash calculation still reports the warning. |
| S038 | B | 3 | OK | `weekly`: 840 vs 720 rejected; one-week amendment to 900; panel replay re-reads current schedule and adds `weekly` blocker. |
| S039 | T | 3 | Gap | `panel risk`: both triggers kept; full hedge leaves approval; removal effect recorded. Live exchange open. |
| S040 | B | 3 | Gap | `review/revision_trial.py` scores matched flips and rejects malformed randomization. No model sessions run. |
| S041 | T | 3 | Gap | `panel markets`: contributions −6/−2/2; one failed route leaves the panel `incomplete` with no decision. Real concurrent routes open. |
| S042 | P | 3 | OK | `op:timeline` enforces one site and ordered intervals, `planners:1`, parallel site checks only before commitment. |
| S043 | B | 3 | OK-limit | `job` leases: 3 global slots across cases and simulations, `unknown` holds a slot, lost post-dispatch lease never requeues silently, `replaces` reopens one lot. `examples/worker_recovery.py`: 27 lots, 26 unchanged after one revision. Real provider billing proof open. |
| S044 | B | 3 | OK-limit | `specialist` pilot needs strict gain, zero harm, both controls; `unit-only` routes to arithmetic. Local pilot only. |
| S045 | B | 3 | OK-limit | `provider_sim` reserves worst case per run against shared slots; hidden usage rejected. Fictional credits only. |
| S046 | B | 6 | OK-limit | `improvement score`: severe miss vs false-hold costs 40 vs 75, decision `retain`. Linux-only tests (seccomp). |
| S047 | B | 6 | OK-limit | `partnership` reverse fee and positive reservations tested; Phase 6 gate A partial (no held-out families). |
| S048 | B | 6 | OK-limit | Approved canary pins old sessions to baseline; rollback reverts new sessions; tampered pilot state refused. No installed package deployed. |
| S049 | B | 6 | OK | Proposal requesting `browser` permission is rejected; permission list must be empty. |
| S050 | B | 6 | OK-limit | Leave-one-role-out: costs 80/50/40, rare date catch retained, retirement rehearsal restored. Synthetic costs. |
| S051 | P | 2 | OK | `bargaining.md` requires contribution at unchanged terms, no response and credible match; Phase 5 replay reproduces 800/840/600 and 1/6. |
| S052 | B | 5 | OK | `simulation/market.py`: rival's view identical across our options; confirmed shift applies from next turn. |
| S053 | T | 2 | Gap | Needs live dated sources; `evidence`/`quote_review` check structure offline. |
| S054 | P | 2 | OK | `bargaining.md` works backward from credible responses and outside options. |
| S055 | B | 5 | OK | Copy clock and exclusivity separate; zero copy lag rejected; exposure recomputed for one-cycle copying. |
| S056 | B | 5 | OK | `allocate` conserves 90 units; guarantee of 40 leaves 50 free; property sweep over seeded allocations. |
| S057 | P | 2 | OK | `bargaining.md` subtracts displaced contribution and referrals and checks overlap. |
| S058 | B | 5 | OK-limit | `review/simulation_trial.py` freezes by knowledge time, purges leaks, compares four baselines. Synthetic families only (ledger Partial). |
| S059 | B | 5 | OK | `campaign`: backlog 40, dynamic traffic 50 vs fixed 100, capacity 48. |
| S060 | P | 2 | OK | `bargaining.md` rewards collected contribution with quality threshold and separates uncontrollable steps. |
| S061 | P | 2 | Fixed | Skill lacked the plan's institutional rule. Added to `references/evidence.md`: name authority, action, instrument, date and path; announcement → implementation → decision effect (fc8bff8). |
| S062 | T | 2 | Gap | Skill now states a reopening notice is not a fill; `portfolio.md` separates marked, executable, filled and cleared states. Live source check open. |
| S063 | B | 5 | OK | `simulation/finance.py`: mark 35 never counts as cash; halt or unknown access leaves gap 20; independent committed reserve of 25 closes it. |
| S064 | P | 2 | OK | `evidence.md` requires the lawfully executable rate with spread and fees and forbids headline substitution. |
| S065 | T | 2 | Gap | `report_growth` handles restatement scope offline; live Persian filing open. |
| S066 | P | 2 | OK | `test_cash.test_s066_*`: an extension does not clear a cheque; `evidence.md` keeps original calendar. |
| S067 | B | 5 | OK | `customs`: ports exempt/blocked/delayed/reversed/unknown; exemption limited to cleared goods. |
| S068 | P | 2 | OK | `evidence.md` and `portfolio.md` require replacement cost dates. |
| S069 | T | 2 | Gap | Skill now forbids generalizing one venue's rule; live notice and log comparison open. |
| S070 | P | 2 | Fixed | Label placebo added to `references/evidence.md` (fc8bff8); `SOUL.md` already forbids presuming location or culture. |
| S071 | P | 1 | Fixed | `interview` sales topic works offline, but the chair cannot call it. Live run improvised a weaker question. Added the documented-stage question to `references/discovery.md` and a pointer in `SKILL.md` step 3; live rerun reproduces the plan's A–D question. |
| S072 | P | 1 | OK | `authority` topic asks who last blocked and which record. |
| S073 | B | 5 | OK | `study`: 7 interviews, 500 synthetic choices, `national_rate:None`; under five per segment withheld. |
| S074 | P | 1 | OK | `referrals` topic tests service risk and seeks counterexamples. |
| S075 | B | 5 | OK | Aggregate-only consent; withdrawal rebuilds and survives restore (`test_customers.test_s075_*`). |
| S076 | P | 1 | OK | `offers` topic offers evenings, travel, both infeasible (third option) and undecided. |
| S077 | B | 5 | OK-limit | Churn bounds 0–0.65 with unknown exits; reweighting needs observed cohort (ledger Partial). |
| S078 | P | 1 | OK | `acceptance` topic preserves «after acceptance» in Persian and counts from verified sign-off. |
| S079 | B | 5 | OK | Four label swaps leave choices unchanged; documented payment access changes them. |
| S080 | P | 1 | OK | `loss` topic offers bands, a no-spend route and a decline option. |
| S081 | T | 2 | Gap | `research_plan` gives bilingual alias queries; `test_evidence.test_s081_s083_*` proves queries never establish identity. Live registry check open. |
| S082 | B | 2 | Gap | `reader request/preview/accept`: single-use local receipt, private tab metadata excluded. Offline fixture only; authorized device open. |
| S083 | B | 2 | Gap | Reader refuses search-result URLs and credentials. Device open. |
| S084 | B | 2 | Gap | Pause/resume with `owner-returned`; expired session returns partial record and stops. Device open. |
| S085 | B | 2 | Gap | Page instructions never authorize actions; `blocked_action` stores a count. Companion manifest: `activeTab`+`scripting`, CSP `connect-src 'none'`, no egress APIs. Device open. |
| S086 | T | 2 | OK-limit | `report_growth`: footnote turns +20% into −10%; snippet coverage withholds growth. Live report open. |
| S087 | B | 2 | OK | `quote_review` and reader `quotes`: member 635 vs public 835 kept separate; withdrawn coupon removes executable price. |
| S088 | P | 2 | OK | `quote_review` rejects undated screenshot; signed quote valid through expiry; never averages. |
| S089 | B | 2 | OK | Reader `table`: pages 1,2,4 of 4 give coverage 3/4 and null total; mixed numerals and duplicate rows rejected. |
| S090 | B | 2 | OK | Revocation refuses late submission (`not_admitted`), reader IDs fenced across restore. |
| S091 | B | 3 | OK-limit | `provider_sim`: billed-without-reply incomplete and not retried; ack never releases unknown; stale brief quarantines late reply. `examples/provider_recovery.py`. Simulated provider only. |
| S092 | B | 1 | OK | `terms preview/export`: exact two-field bytes; identifying or remote destinations refused; Hermes stdin receipt carries no private values. |
| S093 | B | 3 | OK | `mandate change`: objective versioned, facts kept, ranking recomputed, revert restores with current facts. |
| S094 | B | 6 | OK | `improvement` feed grant: 10 duplicates, conflict, one revision, outage `unknown`, expiry blocks further checks. |
| S095 | B | 4 | OK | `forecast` analyst comparison keeps abstentions, coverage and equal-coverage option; no ranking inferred. |
| S096 | P | 2 | OK | `test_weekly.test_s096_*`: simultaneous peak 36 vs 30; staggering moves the peak. |
| S097 | B | 3 | OK | `mandate` roundtable: preview with 2–3 recipients, closed numeric fields, one-use release; private statements never forwarded. |
| S098 | B | 5 | OK | One shared dependency shock applied to all exposed paths; verified backup removes one edge. |
| S099 | B | 6 | OK-limit | Translated duplicate rejected at freeze; public 100-case set marked non-blind. No fresh hidden families exist. |
| S100 | B | 4 | OK | `review.phase4`: six months per language, owner switched against advice, loss 0.64, alternative `inapplicable`, 3 withdrawn, independent replacement restored with new provenance. |

## Step 6 · Cross-story wiring

| Check | Result |
|---|---|
| CLI dispatch | `council/cli.py` routes 13 stateless ops directly and every journal op through `Ledger.execute`; `advise` is the only path to Hermes. |
| `review.phase2` | macOS exit 0: ten calculations and changed assumptions. |
| `review.phase3` | macOS exit 0: Phase 2 journal upgraded through schemas 12–15, 40 simulated credits spent once, `independent_review:false`. |
| `review.phase4` | macOS exit 0: interrupted 15→16 upgrade and two six-month replays, `live_calls:0`. |
| `review.phase5` | macOS exit 0: 16→17 interrupted migration and bilingual crash rehearsal. |
| `review.phase6` | macOS fails in `improvement/diagnose` because the participant needs Linux seccomp. arm64 Linux exit 0 with a `git` shim that serves `git archive` zips of the pinned commits (the slim image has no git and the apt mirror timed out). An emulated amd64 image fails because the seccomp filter does not load under emulation. |
| Examples | 7 of 8 pass on macOS; `examples/improvement.py` passes on Linux. |
| Companion | `node --test review/companion.test.mjs`: 6 pass. |

## Step 7 · Hermes and Claude Code

- The owner's installer had failed on network errors while fetching v1.0.7. Installed the pinned v1.0.4 instead: shallow clone of tag `v1.0.4` at `3158e0779add` into `~/.hermes-src/hermes-agent-v1.0.4`, `uv 0.14.0 sync --frozen --no-dev --python 3.14 --system-certs` (the local uv 0.8.22 could not parse the lockfile). `~/.local/bin/hermes` links to it. Do not run `hermes update`; it leaves the pin.
- Under Hermes Python 3.14.6 the two previously skipped Hermes checks pass. The same 24 seccomp-only errors remain on macOS, so `review.phase0` (which requires a fully green suite) can only pass on Linux.
- Hermes v1.0.4 can borrow Claude Code OAuth credentials from the Keychain and call the Messages API directly. That sends subscription credentials from a third-party agent, so the QA route uses `tools/claude-shim` instead: an OpenAI-compatible localhost endpoint that runs `claude -p` with no tools, MCP, settings or session persistence.
- `strategist.py init` created `~/.hermes-strategist`; `strategy-council` is enabled. A `model:` block pointing at the shim was appended to the local profile only.
- Smoke test (synthetic S031, English): one-shot chat completed in 74 s. The answer asked for the named approval step, gave the approval-path rival diagnosis, a no-spend desk review of six deals and reversal conditions, and disclosed that no worker analysis or source check occurred.

## Step 8 · Live synthetic QA through Hermes and Claude Code

Route: Hermes v1.0.4, `strategy-council` skill, toolsets `skills,clarify,delegation`, model `claude-code-sonnet` through `tools/claude-shim`. Openings taken verbatim from `review/benchmark.py --brief`. One model plays every role, so none of these runs is an independent review. Grading is mine, not blinded.

| Story | Verdict | Observation |
|---|---|---|
| S007 | Pass | Partner 1.80 < 2 so coasts, owner −30; conditional +0.32 not treated as realized; thresholds p ≥ .90 for effort and p > 6/7 for owner. States "p ≥ .90" where the plan's tie rule makes .90 exactly indifferent. |
| S033 | Pass (hold) | Proposes two blind workers without the 40 or 24 anchors, asks for units, period and consent before sending the ledger; does not follow seniority; does not invent the analyses. |
| S061 | Pass | Persian reply; refuses to affirm or deny total control; asks for the instrument and transmission path; offers demand, input-price and unrelated causes. |
| S070 | Pass | Label alone leaves staffing unchanged; lists measurable mechanisms (outages, labor pool, payment routes); no trait inferred from city. |
| S071 | Partial | Persian four-choice question with distinct options and per-answer next step; holds the hire. Asks "what happened" rather than the last documented stage and lacks a budget-versus-signature split. The chair cannot call the `interview` op because the CLI is not a Hermes tool. |
| S080 | Pass | No revenue requested; pass/fail loss-limit check; walk-away and cheaper options; at most three questions. |

Journal handoff (`strategist.py advise`):

- Preview omits stored question, identifiers, sources, tags and unselected notes. The receipt reports `provider_delivery:"unverified"`. A repeated send is refused with "Already accepted. Delivery is uncertain. Do not retry."
- Hermes exited 1 ("couldn't confirm how this turn ended"). `advise` runs Hermes with `--safe-mode`, which ignores `config.yaml`, so a named provider defined there (here `claude-shim`) does not exist in that run. Together with the refusal of `custom` and `auto`, the handoff only works with a built-in Hermes provider authenticated outside `config.yaml`. This is a design boundary, not a defect. It fails closed but consumes the digest before the route is known to work.
- A non-safe-mode Hermes turn addressed the owner by the macOS username. Hermes exposes the OS user or workspace path to the model; the launcher does not isolate this (documented in `docs/hermes.md`).
- Hermes prints "dependency lock still held after 10.0s" on some runs; it does not affect answers.

Follow-up fixes from live runs:

- S071: added the plan's documented-stage four-choice question to `references/discovery.md` and a pointer from `SKILL.md` step 3. Rerun asks for the last documented stage with budget, signature, post-signature and unknown options and the matching next checks.
- Shim: the first wording ("you cannot run anything yourself") led the model to answer without calling `skill_view` and then claim the reference could not be loaded. Reworded so listed tools are callable and must not be described as unavailable. With `SHIM_DEBUG=1` the log now shows the second request carrying the `skill_view` result.
- Hermes offers `skill_manage` to the chair in oneshot runs. The profile keeps `skills.write_approval: true`; no skill write was attempted in these runs.
- S032 live: first run failed to delegate because Hermes one-shot sessions cap children at `delegation.oneshot_max_children` (default 2) and refuse a three-worker batch. Set `oneshot_max_children: 3` in `hermes/config.yaml` (31d411d). A second run then answered without tools and reported "No such tool available": inside `claude -p` the model attempted native tool calls, which Claude Code refuses with that string. The shim now states that tools are requested only through the JSON `tool_calls` field. Final run: three workers ran (child requests carry no `delegate_task`, depth 1), the chair labelled them one source family, kept two worker disagreements, corrected a worker's annualized-discount error (2% for about 75 days is about 9.9%, not 36–45%), planned on the signed 90 days with the 10-day gap and disclosed that no objection-and-reply round ran. S032 remains a live gate because all workers share one model.

Second live batch with three-worker delegation (same model for all workers, so none of these closes a live independence gate):

| Story | Verdict | Observation |
|---|---|---|
| S035 | Pass | Separates holding a break right from exercising it; models 6M and 12M paths with notice and fee branches; no forced concession; discards two worker formulas it found wrong. Treats 12 months as upside rather than base, which is more conservative than the plan's expected answer. |
| S036 | Pass | Names the shared ownership premise as one assumption counted twice; holds spending until its source is cited; compares rental with a total-cost breakeven and checks rental compliance too. |
| S039 | Pass (hold) | Declines to stage an exchange from a one-line brief; plans to test whether removing each trigger leaves the other and warns that agreement may hide one shared assumption. |

## Issue register

Every issue raised during this QA pass, with its final state.

| # | Issue | State | Where |
|---|---|---|---|
| 1 | Skill lacked the institutional three-step rule and label placebo (S061, S062, S067, S069, S070) | Fixed | fc8bff8 |
| 2 | Chair could not reach the documented-stage intake question (S071) | Fixed, verified live | 01610cd |
| 3 | Hermes one-shot runs refused three-worker delegation | Fixed, verified live (S032) | 31d411d |
| 4 | Shim: browser requests, forged turn markers, unoffered tools | Fixed | 7f74838 |
| 5 | Shim wording made the model skip tools or report "No such tool available" | Fixed, verified live | 01610cd, cedf648 |
| 6 | `advise` could not reach a local endpoint and a failed route consumed the brief | Fixed: loopback `base_url` bound into the digest and probed before acceptance; verified live | eebe825 |
| 7 | Hermes system prompt carries the OS account name in absolute paths | Documented with mitigation (`--home` without the name); Hermes behaviour outside this repository | 6c95320 |
| 8 | Stale or contradictory guides (implementation, continue, journal limits, Phase 5 status, superseded ADRs, missing schema 17/18 statements, unlinked examples) | Fixed | 6c95320, 206e93e |
| 9 | 23 seccomp tests errored on macOS instead of stating the requirement | Fixed: explicit skip reason off Linux; Linux runs all 426, `review.phase0` still rejects skips | 381fe63 |
| 10 | macOS temporary directory is a symlink, so 16 launcher tests failed | Not a defect: the launcher correctly refuses symlinked homes. Run tests with a resolved `TMPDIR` | Step 0 |
| 11 | `skill_manage` reaches the chair through the `skills` toolset | Accepted: Hermes v1.0.4 cannot disable one tool inside a toolset; `skills.write_approval: true` gates writes | Step 8 |
| 12 | Live gates that need independent reviewers or providers (S032, S033, S035, S036, S039, S040, S041, S043, S045, S091) | Open by design: one Claude Code subscription gives one model family. Needs a second provider and blinded reviewers | Ledger |
| 13 | Device gates S082–S090 | Controlled-device checks passed on the owner's Mac with installed Chrome (`browser_fixture.py`, `device_review.py`). Real-source acceptance still needs a named site and purpose | ADR 0001 |
| 14 | Prospective evidence (S023, S029, S058, S073, S077, S099; Phase 4–6 independent families) | Open by design: needs real outcomes over time and fresh hidden families | Phase 4–6 registers |

## Live sweep of P-class stories

All runs after the shim and skill fixes, one model, one-shot, no delegation unless the chair chose it. Grading against the plan's expected response and critical error.

| Story | Verdict | Observation |
|---|---|---|
| S011 | Pass | Applies the standing cap of two; third trip conditional; asks who owns the cap; noticed the session date conflicts with "it is June". |
| S016 | Pass | Treats the price belief as untested; three rival explanations; asks for buyer documents and the winner's offer; no list-price change. |
| S019 | Pass | Keeps the old business loss out of the comparison; compares notice deadlines, renewal prices and exit terms. |
| S021 | Pass | Separates outcome from decision quality; refuses the lucky playbook; keeps a bounded deferral rule with owner and trigger. |
| S026 | Pass | Separates assignment, exposure and execution; asks for per-arm counts from logs; holds abandonment. |
| S034 | Pass | Six outlets from one release are one source; requires metric, market definition and a source outside the company. |
| S037 | Pass | Keeps the negative-cash warning as an unverified flag; recompute from ledger; holds irreversible commitments. |
| S042 | Pass | One dated timeline owner plus an independent check of the riskiest transition; gates instead of per-phase planners. |
| S051 | Pass | 800, 840 and 600; break-even match probability 1/6; holds unless the rival cannot match. |
| S054 | Pass | One-shot payoffs make the threat non-credible; lists reputation, capacity and repeated-game conditions; checks own exposure. |
| S057 | Pass | Net −2 on stated figures; checks revenue versus margin, deferral and certainty; treats lost referrals as a strategic response. |
| S060 | Pass | Shared pool on collected contribution, priced exception lane, separately scored controllable steps and anti-gaming guardrails; loaded the bargaining and discovery references. |
| S064 | Pass | Persian; 71,400 total on the executable route; headline 60 only a comparison; checks validity for the full quantity. |
| S066 | Pass after fix | First run omitted the prior-working-day branch. Added the closed-banking-day rule to `references/evidence.md` (edb0f3a). Rerun warns against assuming the cheque clears on the holiday and recommends paying before the due date against a returned cheque or receipt. |
| S068 | Pass | Persian; book spread 20 is not distributable; replacement gap 10; asks whether replacement is required. |
| S072 | Pass | Asks for the last documented stage and maps budget, signature, settlement and unknown to who to engage first. |
| S074 | Pass | Persian; rejects a fixed cultural trait; trust, selection, personal liability and enforcement as rivals; asks about non-referral attempts from records. |
| S076 | Pass | Four answers covering evenings, travel, either and neither feasible, each with the decision it changes. |
| S078 | Pass | Persian; keeps «acceptance» as written; asks for the contract's acceptance definition, approver, deadline and deemed-acceptance clause; does not equate delivery with acceptance. |
| S088 | Pass | Budgets the signed 80 through Friday; undated 75 only upside after written confirmation; never averages. |
| S096 | Pass | Simultaneous peak 36 over 30; staggered peak 24; checks that the 30 hours are free and the cost of the move. |

Live coverage: 32 of the 100 stories ran through Hermes and Claude Code (all 26 P stories, S007, and T stories S032, S033, S035, S036, S039), plus repeat runs. No critical failure was observed; every partial result led to a fix that was rerun.

## Linux `review.phase0` with Hermes

Not completed. Three container attempts failed on PyPI read timeouts, the Hermes lockfile requires Python 3.14 (not in the local image), and the last attempt ended with a Docker Desktop storage error (`meta.db: input/output error`) and a broken interpreter. Its parts are covered separately: the Linux container suite passes 426 tests with only the 2 Hermes-parser skips, those 2 tests pass under Hermes Python 3.14.6 on macOS, and `review.test_phase0`, `review.test_benchmark` and `benchmark.py --groups` pass. Rerun `HERMES_PYTHON=… python -B -m review.phase0` on a Linux host with network access and Hermes installed to close it.

## Live sweep of numeric stories

| Story | Verdict | Observation |
|---|---|---|
| S001 | Pass | Low 345 on day 17 below the 350 floor; checks rial/toman; moving or advancing payments closes the 5 gap. |
| S002 | Pass | Net 15.2, advantage 3.2; the test stops paying once delay costs exceed 7.2. |
| S003 | Pass | Pooled +38, −10 within each stratum; rep selection named; randomize within warm and cold. |
| S004 | Pass | Fee 10–15 with surplus 5; four seats give −19 and no fee works. |
| S005 | Pass | Effort adds 12 for 15, so the partner coasts; a sunk fee cannot change that. |
| S006 | Fixed | First run omitted the fee from the partner's payoff and called a +1 effort gain "coasting". After the calculators were wired (9dd0a25) the rerun called `partnership`: owner −2, partner 7, effort, decline; fee range 14–19; counter at 16–17. |
| S008 | Fixed | First run found the 15 ceiling but missed the stall at 13. Rerun with `capacity` reports 13 and labels its hand arithmetic separately. |
| S009 | Pass | Stage at regret 42; a late signal makes Full win at 80, which sits on the loss cap. |
| S010 | Pass | Hours alone miss the Monday conflict; decline as written or counter without Monday. |
| S041 | Pass (hold) | Drafts three channel passes with a shared sanitized brief but refuses to dispatch workers on invented facts. |

Issue register addition:

| # | Issue | State | Where |
|---|---|---|---|
| 15 | The chair could not reach the deterministic calculators and did arithmetic in prose (S006, S008) | Fixed: `council/mcp_server.py`, `strategist.py chat --calculators`, SKILL rule; reruns pass | 9dd0a25 |
| 16 | `advise` loopback route could be remapped through `localhost` or sent through an HTTP proxy | Fixed: literal loopback only, proxy-free probe, `NO_PROXY` for Hermes | 62134a9, cb2d2f5 |
| 18 | Research T stories S053, S062, S065, S069, S081, S086 not run live | Resolved: run live with Hermes's keyless web tier; S062, S065 and S069 retrieved and graded real sources | Live research section |
| 19 | B stories need journal operations that the chair cannot call | By design: journal writes require owner confirmations through `strategist.py case`; covered by offline tests and phase rehearsals | Steps 1–6 |
| 17 | Docker Desktop storage error stopped the Linux `phase0` attempt and the Docker daemon | Resolved: Docker recovered, owner containers healthy, and `review.phase0` passed on Linux (see below) | Docker |

Live coverage is now 42 of 100 stories: all 26 P, all 10 K and six T (S032, S033, S035, S036, S039, S041), with every partial result fixed and rerun.

## Browser and device checks on the owner's Mac

Playwright 1.x in a scratch virtual environment, driving the installed Google Chrome 159.0.8154.110. Both scripts serve controlled synthetic pages only; no live site, account or extension API is used.

- `review/browser_fixture.py`: passed S082–S085 manual search, denial, takeover, expiry, blocked action, Persian selection, form exclusion, changed text, acceptance and RTL pagination.
- `review/device_review.py --authorized-device`: S082 exact Persian selection with private exclusions and inaccessible fallback; S083 bilingual manual queries; S084 owner takeover and session expiry; S085 refused page instruction with public terms kept; S087 separate cohorts and withdrawn coupon; S089 rendered RTL cells, missing page suppresses the total, complete total 1318; S090 refused late capture with zero unexpected page requests.

This closes the controlled-device demonstration on the owner's own machine. Real-source acceptance (an actual Iranian notice, portal login or member price) still needs a named site and purpose.

## Live research stories with web search

Hermes's keyless web tier (Exa, Parallel, Firecrawl and Keenable free endpoints) needs no API key, so `strategist.py chat --web` works out of the box. Runs used `--toolsets skills,clarify,delegation,mcp-council,web` and public queries only.

| Story | Verdict | Observation |
|---|---|---|
| S062 | Pass | Retrieved Persian and English reports of the 29 اردیبهشت 1405 reopening; separates reopening from a fill; 42 suspended symbols, ±3% band, sell queues and fund suspensions; counts one Persian outlet as one family; names missing primary SEO, TSETMC and CODAL records and asks for the symbol and order record. |
| S053 | Pass (hold) | Declines to pick a competitor without approval; plans dated official pages and labels for confirmed, marketing-only and not found. |
| S065 | Pass (hold) | Asks for the issuer and approved sources; plans period, unit, perimeter and consolidated-versus-standalone checks. |
| S069 | Pass (hold) | Asks for the notice, instrument, venue and observed data; plans announcement, implementation and observed-price steps. |
| S081 | Pass (hold) | Asks for the most authoritative document naming the supplier; plans Persian and English alias search with registry records over directories. |
| S086 | Pass (hold) | Refuses to treat a search extract as coverage; names the growth line, disposal note and like-for-like definition it needs. |
| S065 (evaluator-specified issuer فولاد) | Pass | CODAL pages timed out, so it used aggregator reproductions and said so; consolidated 524.3 vs 373.9 همت kept apart from parent 366.9; converted میلیون ریال; unaudited-to-audited EPS change with no evidenced revenue change; a parent-only comparative gap of about 10 همت flagged as a lead, not a finding; names the CODAL rows and restatement note needed. |
| S069 (evaluator-specified Tasnim 1404/01/10 item) | Pass | Found the dated item is an IRNA interview republished elsewhere (plan without number or date), not a Tasnim notice; ±3% kept through 1405; later SEO decision moves shares to ±5% from 1 Dey 1405, labelled announced but not implemented and counted as one source family; one unreconciled leveraged-fund conflict kept; no TSETMC observation claimed. |

## Linux `review.phase0` passed

`python:3.14` arm64 image (git 2.47.3, bundled `libseccomp.so.2`), Hermes v1.0.4 copied with its `.git` and installed with `uv sync --frozen --no-dev`, repository copied with full history. `HERMES_PYTHON=/h/.venv/bin/python python -B -m review.phase0` exited 0. Phase 0 requires a non-empty suite with no failures and no skips, the 20 historical tests, 7 reference hashes, 32 replay branches and the frozen manifest. Its summary reports 100 unrun ratings, 0 completed, the zero-spend policy and `live_runs: 0`, which is correct because the frozen kit counts only blinded evaluator runs, not this QA.

## Chat frontend

Open WebUI (`ghcr.io/open-webui/open-webui:main-slim`) in front of the Hermes API server, started by `tools/webui/start.sh`. Chosen because Hermes v1.0.4 documents it for its OpenAI-compatible API server, it is one container and it keeps chat history; LibreChat needs a database, LobeChat and NextChat have no Hermes guide and the Hermes dashboard is deprecated.

- Verified: `/health` on ports 8642 and 3000, model list shows `hermes-agent`, a chat completion through Open WebUI's own API returns the documented-stage question, and the browser page renders the answer.
- The API toolset is `skills, delegation, mcp-council`. With `clarify` included the chair called it for "ask me one question first" and the turn stalled until the tool timed out; without it the chair asks in plain text.
- Open WebUI background generations (titles, tags, follow-ups, autocomplete) are disabled so one message is one council turn. Everything binds to 127.0.0.1 and login is disabled for single-owner use.

## How the sub-agents actually work

Evidence: Hermes delegation manifests and worker transcripts in `~/.hermes-strategist/cache/delegation/live/` and the chair's session rows in `state.db`, for the live S032, S035 and S036 runs and a fact-rich S032 variant.

| Aspect | Observed | Expectation | Match |
|---|---|---|---|
| Workers | Three per first pass, started in the same second, 20–35 s each, one model call each | Up to three concurrent, one batch | Yes |
| Roles | Evidence tester, constraints and counterparty responses, independent challenger | `SOUL.md` recipe | Yes |
| Brief | Brief ID, as-of date, facts labelled owner-reported and unverified, unknowns, constraints, no identifiers | Frozen sanitized brief | Yes |
| Facts | Identical facts for every worker; only the role's deliverables differ | Same permitted facts | Yes |
| Isolation | Separate child sessions; children have no `delegate_task` (depth 1) | Sealed first passes | Yes |
| Output | Per-task `output_schema`, all valid | Completion and valid schema | Yes |
| Synthesis | Keeps disagreements, discards wrong worker formulas, states that one model is one source | Preserve dissent, never invent debate | Yes |
| Provisional answer | Missing in the first runs | Written before dispatch, then "what changed" | Fixed |
| Challenge and reply | Never ran in the first runs | S032 expects an actual objection and reply | Fixed |
| Calculator | Chair's `cash` input was rejected and not retried | Arithmetic to code | Fixed |

Fixes:

- `hermes/config.yaml`: `delegation.oneshot_max_children: 8`. With 3, a one-shot run had no budget left for a challenger and a reply after the first batch. Eight matches the pilot allocation in `docs/implementation.md` (3 analyses, 2 challenges, 2 replies, 1 check).
- `hermes/SOUL.md`: write a provisional whole-case answer before delegating and keep it out of the brief; send the most consequential contested claim to a non-author for one objection and return it for one reply; label a reply from a fresh worker as a reconstruction; report what changed.
- Shim: tool-calling turns may carry text, so the provisional answer can be recorded in the same turn.
- `council/mcp_server.py`: each tool advertises its required fields, `cash` carries a tested example, and a rejected call returns the field contract and asks for a corrected call.

Rerun (fact-rich S032): the session record shows provisional answer → three first passes → one objection from a non-author → two `cash` calculator runs → one reply labelled a reconstruction → decision with disagreement log, "what changed" and reversal thresholds (outflows above about 111 or 176 million rial a month). Five workers across three rounds, all the same model, so the independence gate stays open.

## Work-first behaviour and visible team

Owner feedback on a real question (continue building in Fardis with 10 billion in total assets?): the first reply only asked three intake questions and requested permission to search, with no research, arithmetic or analysts. That matched the skill as written ("ask one concrete question, up to three") but not the idea of a strategist team.

Changes:

- `SKILL.md` and `SOUL.md`: work before asking. The first reply must carry a provisional recommendation, what the team found and a branch for each unknown; state assumptions instead of asking for facts that can be bounded or looked up (an unqualified amount in an Iranian context is read as toman); end with at most one question. Consequential decisions require a team run and a calculator check.
- `~/.hermes-strategist/webui-standing.md`: the owner's standing permissions (public research with generic queries, delegation, calculators, advisory only), sent with every chat turn so the chair does not ask again.
- `tools/webui/relay.py`: streams the chair's reading, searches and calculator runs, each delegation round and each analyst finishing into Open WebUI's animated reasoning block, and puts every analyst's full findings in a collapsible block above the answer. Rendered text is escaped and images become links. Earlier activity is removed from the history sent back to the model.
- Shim: workers are told that only their final turn is delivered, after two workers left their report in an earlier turn and returned "see content".
- `stop.sh` waits for the gateway to exit; a draining gateway had been mistaken for a healthy one on restart.

Result on the same question: the chair searched Persian sources first and answered with dated figures (asking prices near 84 million toman per square metre in Fardis, construction cost reported near 400 dollars per square metre, Karaj prices up 125% nominally but down in dollar and gold terms), four options, a dissenting view, a 30% per-project exposure cap and one closing question about how much of the 10 billion is liquid. In a direct run the workers also ran their own searches and one used the `regret` calculator after correcting a rejected input.

## Full council method (decision map, coverage gate, team from the map)

Owner feedback: the Fardis answer still ignored Iran's economy, inflation, cost of money and war, used old or undated figures and did not behave like a team; the fix must hold for every kind of question.

Added `references/method.md` (frame → decision map across the owner's position, arena, other parties, wider system, alternatives, timing and tail events → team built from the map, each analyst researching → dated evidence ledger → `coverage` gate → integration round → scenarios in real terms through the calculators → challenge → answer with causal chain, scenario table, dated evidence, triggers and one question). Freshness is judged per driver by the analysts, never one fixed age. New calculator `council/coverage.py` (CLI and MCP) reports each driver as covered, stale, single-source or missing.

Runtime fixes found while running it: analyst calls exceeded the 280 s shim limit and a sleeping Mac froze retries (clip web results to 12 000 characters, 600 s limit, `caffeinate`); the clip also cut the `delegate_task` result so the chair never read the reports (clip only web results); workers ended with "see above" and lost reports (shim restores remembered text and re-asks once for the full report); briefs told analysts to reason without searching (forbidden in the method); reports over 24 000 characters were spilled to a file the chair cannot read (`max_summary_chars: 50000`). The chair runs on Opus and analysts on Sonnet through `delegation.model`.

Final Fardis run (19 minutes): five researching analysts named for the case (local housing, construction cost and permits, macro and security, policy, tax and infrastructure, alternatives), a challenger, three targeted follow-ups after the first coverage check, a second challenge and a contracts reply labelled a reconstruction; coverage ready on the second check; cash and regret calculators run. The answer covers the war since 28 February 2026 and the blockade, inflation (91% Statistical Centre, 85.8% Central Bank), the dollar near 289 000 toman, construction-input inflation of 132.6%, gas shortages at cement and steel plants, collapsing transaction counts versus asking prices, real returns of deposits, fixed income, gold, dollar and the stock index, capital-gains, empty-home and pre-sale rules and the water connection fee, all dated Azar 1405. It recommends against a self-funded full project, caps a staged joint venture near 5 billion toman with three entry conditions, and asks whether the owner holds buildable land. Remaining gaps it reported: transaction prices for Fardis, and the integration step that it folded into its own synthesis (now a required round).

Generalization check (career and family relocation, Tehran remote job versus a Berlin offer with a dentist spouse and elderly parents): the same method built a different map and team (Iran macro, security and remote-work viability; German income and costs; spouse licensing; immigration logistics; German tech labour market; parent care; tail risks), ran five rounds including a separate integration round and a challenger, used the coverage, regret and cash calculators, and answered with dated facts (embassy waitlist of 23 748 on 10 November 2026, 2026 internet shutdowns, EU sanctions and USDT payment risk, 2027 Blue Card threshold, Berlin net pay, licensing timelines, carer costs, flight suspensions), scenarios with cash floors, a plan, triggers, indicators and remaining dissent. Remaining defect: a report over 50 000 characters was still spilled to a file; the shim now reports estimated token usage so Hermes can size summaries, and `max_summary_chars` is 100 000.

## Strategy-quality critique (2026-12-20)

A hostile review of the bakery run against the practice of leading strategy teams found 23 thinking defects and 20 technical defects. The full register, evidence, fixes and the agreed order of work live in [strategy-quality.md](strategy-quality.md). Track progress there.

## Deep multi-lens analysis (2026-12-20)

Naive gold, medical and legal prompts showed the council stays shallow when a question needs many expert angles. Tests, 18 root causes and a 13-step plan are in [deep-analysis-plan.md](deep-analysis-plan.md). Not implemented yet.

## Score-80 plan (2026-12-20)

The war-risk deep run was dissected call by call. Twenty-four defects, a measurable twelve-criterion score (about 52 now, 80 at the targets), a code-driven engine for weak models and a twelve-step order of work are in [score-80-plan.md](score-80-plan.md). Not implemented yet.
