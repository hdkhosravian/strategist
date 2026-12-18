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
