# Story-by-story QA plan

Branch: `qa/story-audit`. Owner request, 18 December 2026.

## Goal

Check every development story S001–S100 against the plan, the phase registers, the ADRs and the code. Confirm that each story's required behaviour exists, is wired into the CLI and journal, is covered by a test that exercises the expected response, the changed condition and the critical error, and does not break neighbouring stories. Fix defects as they are found. After the offline audit, install Hermes and connect it to Claude Code for live synthetic QA.

## Decisions

| Topic | Decision |
|---|---|
| Unit of work | Stories S001→S100 in numeric order. Related audit rows (R01–R14, A01–A39 in `review/repairs/ledger.csv`) are checked with the story they touch. |
| Defects | Failing regression test first, then the minimal fix, then the full suite, then one commit per fix on `qa/story-audit`. No push without approval. |
| Concurrency | One worker at a time. No parallel agents. |
| Usage stop | Originally a pause after each 20-story block. After block 2 the owner asked for continuous work without pauses. The 92% weekly-usage limit still applies and is enforced by the owner. |
| Live model | Claude Code subscription through headless `claude -p` behind `tools/claude-shim`. No Anthropic API billing. No credential is written to the repository or to any config file. |
| Data | Synthetic story briefs only. No personal data in prompts. |

## Per-story checklist

For each story, record the result in `docs/qa/findings.md`.

1. **Spec.** Plan entry: brief, expected response, changed condition, critical error, phase, responsible function, reference file. Phase register row and ledger status.
2. **Class.** K, P, T or B. P stories are checked against the skill reference text. K and B stories are checked against code.
3. **Code path.** Find the `op` and module that implement the story. Confirm the CLI dispatch in `council/cli.py` reaches it.
4. **Wiring.** Confirm the inputs come from the journal or request as specified, the outputs feed the next consumer (recall, brief, board, cash, outcomes, lineage, revocation), and the protection file and case version are honoured.
5. **Tests.** Find the test that covers the expected response, the changed condition and the critical error. Run it. Add a missing case when one of the three is untested.
6. **Verdict.** One of: OK, OK with documented limit, Fixed (commit), Gap (needs live tool or device), Defect open.

## Steps

| Step | Scope | Exit |
|---|---|---|
| 0 | Environment and baseline | Python 3.12 suite on macOS with resolved `TMPDIR`; Linux container baseline with `libseccomp2`; failures classified. |
| 1 | S001–S020 | Checklist complete. Checkpoint. |
| 2 | S021–S040 | Checklist complete. Checkpoint. |
| 3 | S041–S060 | Checklist complete. Checkpoint. |
| 4 | S061–S080 | Checklist complete. Checkpoint. |
| 5 | S081–S100 | Checklist complete. Checkpoint. |
| 6 | Cross-story wiring | Schema ladder 3→18 upgrade path, revocation file, clock fence, CLI dispatch table, examples and `review.phase0`–`review.phase6`. |
| 7 | Hermes and Claude Code | Install Hermes v1.0.4, run `strategist.py init`, add a local OpenAI-compatible shim that calls `claude -p`, smoke-test chat and `advise` on synthetic S031/S071. Checkpoint. |
| 8 | Live synthetic QA | Run selected P and T stories through the chair; record answers against the expected response and critical error. |

## Known environment limits

- macOS temporary directories are symlinks. The launcher correctly rejects symlinked homes, so tests run with `TMPDIR` set to the resolved path.
- The participant and warning sandboxes require Linux and `libseccomp.so.2`. Those tests run in a Linux container.
- Real-device stories S082–S090 cannot be accepted without an authorized device. Offline fixtures are checked instead.

## Status

| Step | State |
|---|---|
| 0 | Done. macOS with resolved `TMPDIR` and Linux container baselines recorded. |
| 1–5 | Done. All 100 stories reviewed; verdicts in `docs/qa/findings.md`. |
| 6 | Done. Phase rehearsals 2–6, examples and companion tests pass (phase 6 and the improvement example on Linux). |
| 7 | Done. Hermes v1.0.4 installed, profile initialized, Claude Code shim connected; journal `advise` works through the shim. |
| 8 | Done. 32 stories run live; every partial result fixed and rerun. |
| Open by design | Independent providers and reviewers, authorized-device checks and prospective outcomes (issue register rows 12–14). |
