# Phase 0 · Offline baseline

**Closed for synthetic development.** This checkpoint follows the [delivery gate](plan/Strategist-Plan.md#delivery-and-decision-gates), [PR 01](plan/Strategist-Plan.md#turn-the-design-into-a-repository) and the [discovery checklist](implementation.md#build-sequence-and-release-criteria). The checklist permits a synthetic case until an owner supplies a real incident. The public cases stay in development. No live model or device access was authorized.

## Acceptance evidence

| Need | Check | Result |
|---|---|---|
| Reproduce the original assessment | [Phase 0 command](../review/phase0.py) compares the original audit with a fresh run on Strategist `7b9ed84` and Hermes v1.0.4 `3158e07` | All 20 historical tests passed. Seven reference hashes, tools, three worker slots, depth one, disabled nesting and all 100 assessment rows matched. |
| Reproduce the simulation | Compare every row of the kit replay | All 32 branches matched. Four had a shortfall, with a maximum of 20 units. The independent buffer removed the gap. These are constructed scenarios. |
| Know what may be used | [Manifest](../review/eval/manifest.json) and negative tests | No allowed models, zero spending limit, paid calls off, no authorized research device and external research off. The checker rejects changes to these defaults. |
| Keep solver inputs separate | Verify the ZIP and the case, opening and rating files by SHA-256. Compare every opening with the two permitted fields. | 100 distinct openings. Only the requested ID and brief leave the opening command. The original archive is unchanged. |
| Keep related cases together | [Benchmark](../review/benchmark.py) and [regressions](../review/test_phase0.py) | Every ID belongs to one development batch. The English S031 and Persian S071 share a batch despite different reporting families. Duplicate assignments, unknown IDs and separating this pair fail validation. |
| Account for missing results | Compare both scorers overall and by family. Test blocked, incomplete, critical and missing ratings. | 100 unrun, zero completed, no pass rate. A record made only of invisible characters cannot qualify as an adjudication or blocker. |
| Let the owner correct an assumption that matters | Replay the [synthetic English and Persian brief](../review/fixtures/discovery.json) in separate temporary journals | Both versions retain prior advice, the decision and the owner's goal. Correcting availability rules out fixed evening onboarding. Reviewing the stalled deals at noon remains feasible. |

The fixture uses invented facts without names, account identifiers or real records. Its two languages share one registration and digest. The test reopens the journal after each operation. It supplies explicit intervals to the calendar calculation. It tests correction and feasibility without claiming automatic interpretation of prose or endorsement by a real owner. The [owner brief](../examples/owner-brief.md) can be used privately for discovery.

## Verification on the current code

Starting from `2696935` with these Phase 0 changes, Python 3.14.10 with the pinned Hermes installation passed all 216 current tests. Standard Python 3.10, 3.11, 3.12 and 3.13 each passed 215 and skipped the Hermes parser integration. All five Node companion tests and the six offline examples in the [continuation guide](continue.md#verify-the-starting-point) passed. Browser interactions in the companion tests were simulated. No live browser session was used.

## Repeat the checks

Use a trusted checkout with the historical Git object available. Run from the Strategist root. The following one-time Linux setup downloads the pinned source, Python and locked dependencies with Git and uv. Skip installation if a clean editable checkout of the same version is already available.

```sh
set -e
scratch=$(mktemp -d)
git clone --depth 1 --branch v1.0.4 https://github.com/NousResearch/hermes-agent.git "$scratch/hermes"
test "$(git -C "$scratch/hermes" rev-parse HEAD)" = 3158e0779add50282a6fa69e16e4eb2a26a9a623
(
  cd "$scratch/hermes"
  UV_CACHE_DIR="$scratch/cache" UV_PYTHON_INSTALL_DIR="$scratch/py" \
    uv sync --frozen --no-dev --python 3.14 --system-certs
)
HERMES_PYTHON="$scratch/hermes/.venv/bin/python"
"$HERMES_PYTHON" -B -m review.phase0
```

The check uses a temporary local clone and home, checks the Hermes import locations and commit, executes the archived audit, replay and scorer, and runs the current Python suite. A mismatch, failure, empty current suite or skipped current test stops the check. It requires no account. The policy applies to this offline workflow. Separate interactive Hermes commands have their own permissions and can incur charges.

For individual checks with standard Python 3.10+ use the following commands.

```sh
python3 -B review/benchmark.py
python3 -B review/benchmark.py --groups
python3 -B review/benchmark.py --brief S071
python3 -B -m unittest review.test_phase0 review.test_benchmark
```

Only give a solver the output of a single opening command in a workspace without repository access. Keep the fixture, corrections, other variants, reviewer keys and group names with the evaluator. Use `--score path/to/ratings.jsonl` for adjudicated records. The group report lists each outcome and marks a group complete only when all members were assessed. A completed group may contain critical failures. Groupings are manually reviewed scheduling units. Neither group counts nor raw case counts establish statistical independence.

## What this closes

The frozen classification remains 10 numerical, 26 advisory, 12 tool-dependent and 52 engineering gaps at the historical revision. No live accuracy was measured. Future comparisons need separate authorization, a defined budget, fresh withheld families and blinded review. The genuine independent objection in the first product demonstration and supervised research on an authorized device remain later work. No owner profile, account, browser, or journal migration is needed to repeat Phase 0.
