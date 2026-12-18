#!/usr/bin/env bash
# Run only from a reviewed working tree with the complete Git history.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${PYTHON310:?}" "${PYTHON311:?}" "${PYTHON312:?}" "${PYTHON313:?}" "${HERMES_PYTHON:?}" "${CHROMIUM:?}"
test -z "$(git status --porcelain)"
git rev-parse HEAD HEAD^{tree}
git diff --check
# A temporary HOME and a clean environment for every subprocess.
scratch=$(mktemp -d)
trap 'python3 -B -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$scratch"' EXIT
offline() {
    env -i HOME="$scratch" HERMES_HOME="$scratch/profile" PATH="$PATH" LANG=C.UTF-8 GIT_TERMINAL_PROMPT=0 "$@"
}
workers=()
for minor in 10 11 12 13 14; do
    variable="PYTHON3$minor"
    if [[ $minor == 14 ]]; then variable=HERMES_PYTHON; fi
    interpreter=${!variable}
    offline "$interpreter" -B -c 'import sys; print(sys.version); assert sys.version_info[:2] == (3, int(sys.argv[1]))' "$minor"
    offline "$interpreter" -B -m unittest discover -s review >"$scratch/$minor.log" 2>&1 &
    workers+=("$!")
done
failed=0
for position in "${!workers[@]}"; do
    wait "${workers[position]}" || failed=1
    printf 'Python 3.%d\n' "$((position+10))"
    log="$scratch/$((position+10)).log"
    cat "$log"
    if [[ $position == 4 ]]; then
        grep -qx 'OK' "$log" || failed=1
    else
        grep -qx 'OK (skipped=2)' "$log" || failed=1
    fi
done
test "$failed" == 0
standard() { offline "$PYTHON312" -B "$@"; }
standard review/benchmark.py
standard review/benchmark.py --groups
standard -m unittest review.test_phase1 review.test_ledger review.test_lineage review.test_brief review.test_handoff
standard -m unittest review.test_transfer review.test_phase3 review.test_phase4 review.test_settlement
standard -m unittest review.test_market review.test_finance review.test_customers review.test_scenario review.test_phase5 review.test_simulation_trial
standard -m unittest review.test_registry review.test_phase6
standard -m unittest review.test_repair review.test_recovery review.test_isolation review.test_validity review.test_comparisons review.test_register
for phase in {2..6}; do standard -m "review.phase$phase"; done
for file in examples/*.py; do standard "$file"; done
offline node --test review/companion.test.mjs
standard review/browser_fixture.py "$CHROMIUM"
offline "$HERMES_PYTHON" -B -m review.phase0
test -z "$(git status --porcelain)"
