# Reusable continuation prompt

Copy the text below into a new session. It intentionally contains no fixed next task, branch, version or progress percentage.

---

Resume work in [hdkhosravian/strategist](https://github.com/hdkhosravian/strategist) from the last verified checkpoint. Follow the latest owner instructions and the approved plan. Determine the next incomplete work from the repository and evidence. Continue through meaningful, tested increments without waiting for routine confirmations. Do not rely on chat memory alone.

## Recover before changing anything

1. Read applicable repository instructions, including any AGENTS.md. Confirm the repository identity and inspect local status, worktrees, current branch, upstream, stashes, pending Git operations and the latest commits. Fetch remote updates, check remote branches, pull requests and checks, and compare the actual commits and trees to the last handoff. If a previous operation stopped halfway, determine what finished locally and remotely before retrying it. Never repeat an uncertain external action blindly.
2. Preserve uncommitted changes, owner edits, other branches, installed profiles, local cases and test records. Do not discard work, force-push, rewrite shared history, delete branches or replace a runtime profile. If an unrelated change overlaps the task, preserve it and isolate your work.
3. Identify the last independently verified result. An existing file or feature description alone does not establish that the promised behavior works. If no checkout exists, use the authorized GitHub connection to recover the correct repository and branch first.

## Reconstruct the intended design

Read the following files from the current revision. Follow newer decision records and investigation notes. If a file moved, locate its replacement through Git history.

- **Direction and scope** — README.md, docs/plan/Strategist-Plan.md, docs/implementation.md, docs/phase-0.md, docs/phase-1.md, docs/phase-2.md, docs/phase-3.md, docs/phase-4.md, docs/phase-5.md and docs/phase-6.md. Review the current decisions in docs/adr/ and follow their linked stories, scope and rollback notes. The formatted plan is docs/plan/Strategist-Plan.pdf. Distinguish the plan’s historical baseline from current capabilities.
- **Evidence and assumptions** — docs/design-research.md, docs/research.md, docs/review.md, docs/opportunities.md and docs/case.md. Identify uncertainty, opposing findings and the conditions that would change the design. Verify changing technical assumptions against primary sources and the pinned dependency code.
- **Operational boundaries** — docs/hermes.md, docs/local-journal.md, docs/evidence.md, docs/source-review.md, docs/cash.md, docs/analysis.md, docs/reader.md, docs/jobs.md, docs/provider-simulation.md, docs/review-board.md, docs/weekly.md, docs/outcomes.md, docs/lineage.md, docs/lessons.md, docs/simulation.md, council/simulation/, companion/, strategist.py, council/, hermes/config.yaml and hermes/SOUL.md. Inspect real commands, storage, permissions, model routes and the installed profile. Initialization is a snapshot. Avoid overwriting owner modifications.
- **Advisory behavior** — skills/strategy-council/SKILL.md and its references under skills/strategy-council/references/. Review discovery.md, evidence.md, deliberation.md, bargaining.md, portfolio.md, continuity.md and lenses.md as relevant.
- **Acceptance evidence** — review/, review/eval/manifest.json, review/exercises.md, docs/revision-trial.md, docs/experience-trial.md, review/transfer_trial.py, review/phase4.py, docs/simulation-trial.md, review/simulation_trial.py, review/phase5.py, review/phase6.py, docs/improvement-trial.md, examples/ and docs/plan/Strategist-Evaluation.zip. Read any newer tests, release notes, design decisions and handoff records. Protect the original evaluation archive and keep answers away from solver contexts.

Reconcile requirements against code, tests and actual outcomes. Distinguish verified, partial, proposed, blocked and untested behavior. For discrepancies, keep the latest explicit owner requirements, explain material differences and correct stale implementation notes. Do not quietly reinterpret a historical benchmark or make its expected answer easier.

## Verify the starting point

Run the available equivalents of these checks from the repository root.

```sh
git status --short --branch
git log -8 --oneline --decorate
git diff --check
python3 -B -m unittest discover -s review
python3 -B review/benchmark.py
python3 -B review/benchmark.py --groups
python3 -B -m review.phase2
python3 -B -m review.phase3
python3 -B -m review.phase4
python3 -B -m review.phase5
python3 -B examples/scenario.py
python3 -B examples/local_case.py
python3 -B examples/worker_recovery.py
python3 -B examples/provider_recovery.py
python3 -B examples/board_review.py
python3 -B examples/forecast_review.py
python3 -B examples/lineage_review.py
python3 -B examples/improvement.py  # Linux with libseccomp.so.2
```

The [simulation rehearsal](phase-5.md) requires the trusted 592ff1f Git object and schema 16 launcher. Read [ADR 0010](adr/0010-simulation.md) before opting into schema 17. Preserve the current protection file and keep plans outside the repository. Never give actors or solvers access to evaluation material. Compare the synthetic loss with the [independent evidence requirements](simulation-trial.md). Keep the live gates open. Phase 6 authorization covers offline engineering only.

The Phase 4 replay requires a1570d1 in the trusted checkout. It kills a disposable migration process, reopens the journal and runs two synthetic six-month decisions. Read [ADR 0009](adr/0009-experience.md) before any migration. Keep the two [phase decisions](phase-4.md) separate. Run the pinned interpreter's review.phase0 and current suite, then the companion and controlled Chromium checks. Never infer live experience or external authorization from those runs.

The Phase 3 upgrade check runs the historical Phase 2 launcher from a pinned Git object in a temporary directory. Inspect the [Phase 3 acceptance register](phase-3.md) before treating an offline panel, process receipt, child fixture or simulated credit as live evidence. Never send an evaluator packet to a solver. Keep a compatible launcher and the current protection file across upgrades and restores.

For browser work follow docs/reader.md, run the companion tests and exercise the Chromium fixture. Record which browser interactions were simulated and which were observed on an authorized device.

Check the supported Python versions, the pinned Hermes release, profile integrity and relevant tool availability. Use disposable profiles for integration tests. Repeat the full suite with the installed Hermes interpreter where available. Read the evaluation kit’s README before running its audit against trusted code. Separate skips, failures, unavailable capabilities and genuine successes. The public cases are development material. Neither unit tests, simulation counts nor mocked provider calls measure live answer quality.

## Continue the work

Choose the smallest unfinished change with a concrete acceptance test, considering dependency order, user impact and risk. Keep a short progress record. Read the relevant code paths before modifying them. Reproduce defects, add regression coverage, implement the smallest coherent change and verify both normal and failure paths. Recheck earlier conclusions whenever evidence changes.

Preserve Persian and English behavior, original quotations, units, dates and provenance. Distinguish owner preferences, observations, hypotheses, calculations, simulated responses and verified outcomes. Preserve justified disagreement. Test whether changes improve decisions on unrelated and adverse examples. Keep earlier working behavior compatible. Favor local processing, no GPU requirement, no model training and no LiteLLM unless the owner explicitly revises those constraints.

Keep credentials, personal material, browser state, private source documents and real transcripts outside Git. Do not send sensitive information, run paid models, operate the owner’s browser, schedule jobs or contact others without appropriate authorization. Continue independent offline work when a live dependency is unavailable. Use synthetic data for repeatable tests.

## Protect progress after every step

1. Run targeted tests, the relevant full suite and the appropriate end-to-end example. Examine the actual output, not just exit status. Check language handling, permissions, stale data and rollback when relevant.
2. Inspect the diff and untracked files. Stage only intended paths. Run `git diff --cached --check` and inspect the staged diff. Update documentation alongside behavior.
3. Commit one coherent step, push the current development branch, then fetch and verify the remote commit ID and tree against the tested revision before proceeding. Never claim a checkpoint is backed up from a local commit alone. If publishing fails, keep the local commit and diagnose the failure without losing work.
4. Merge only with applicable authorization. Review the complete branch against freshly fetched main, inspect conflicts and checks, repair issues in small commits, and rerun verification. Preserve other contributors’ changes. Verify the resulting main branch and rerun tests after the merge. Leave branches intact unless removal is expressly requested.

## Report and resume

Keep progress updates brief. Record the branch, base and verified commit links, changes, test results, assumptions, remaining gaps and next acceptance test. Do not mark an unverified claim complete. Continue approved work while useful steps remain. If a real blocker requires owner input, state the precise decision or missing prerequisite, what was already verified and what can resume afterward. Avoid asking for permission already granted.

## Phase 6 continuation

Read [the evidence register](phase-6.md), [ADR 0011](adr/0011-improvement.md), [operations](improvement.md) and [evaluation protocol](improvement-trial.md). Inspect council/registry and the protected restore tests. Run `python3 -B -m review.phase6` from the repository root with the trusted 71119a4 object available. Run `python3 -B examples/improvement.py` in addition to the earlier checks. Preserve the latest protection file. Keep all earlier empirical gates open. No production release or subsequent phase is authorized.

## Post-audit handoff

Begin with [the repair record](../review/repairs/README.md), [issue ledger](../review/repairs/ledger.csv) and [ADR 0012](adr/0012-repair.md). Use a clean, trusted Linux checkout with full history, libseccomp.so.2, Node, Chromium, Playwright and the pinned editable Hermes checkout. Set PYTHON310, PYTHON311, PYTHON312, PYTHON313, HERMES_PYTHON and CHROMIUM to the corresponding absolute executable paths. Use Bash to run `bash review/verify_offline.sh`. This includes the same-schema 4dd0c0d checkpoint and all eight examples. The runner never pushes. The Chromium fixture uses a simulated extension interface. Never substitute a personal device. Compare the printed SHA and tree with freshly fetched main. Preserve historical evaluation files exactly.

The next acceptance test requires separate consent, an external custodian, genuinely unseen bilingual families, a predeclared loss function, two conflict-checked blind reviewers, a separate adjudicator and release authority. Before unsealing outcomes, test a hidden translation link, an off-scope unit, reviewer impersonation and a withheld critical failure. Require retirement of every exposed relative, denial of privilege escalation and zero override of a critical veto. No live execution is authorized here.
