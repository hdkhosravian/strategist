# Revisiting a warranty objection

The [S023 review](adr/0007-warranty-review.md) tests one narrow question from a past bid. It cannot certify the documents, distinguish every cause of a loss or establish that a reviewer is generally reliable.

## Link the evidence

Use an initialized private journal. Test on a private copy first. A successful review upgrades to schema 11, which older launchers reject. All calls use standard input to `python3 -B strategist.py case`.

1. Register and admit an [observed source](lineage.md) as `dissent` under mechanism `warranty`. Record the objection before the claims are invoiced. A later recollection cannot establish prior warning.
2. Register a separate observed source and admit the invoice as an `outcome` under the same mechanism. Use the actual invoice date in the review. Specify whole amounts in one unit.
3. Register a derived source with those two parents. Supply their aliases, current case version, expiry and any sharing permission. Explicit confirmation means the operator has checked that the warranty was unpriced and the amounts relate to this case.

```json
{"op":"lesson","action":"review","case_id":"CASE_ID","if_version":6,"save_local":true,
 "source_id":"check","dissent":"objection","outcome":"invoice","unit":"toman",
 "margin_before":100,"claims":140,"recovered":20,"invoiced_at":"2026-12-10T12:00Z",
 "valid_until":"2030-01-01T00:00Z","confirm":"review-warranty"}
```

Here, 140 in claims minus 20 recovered consumes the original 100 margin and leaves −20. This workflow requires that net cost consume a positive margin. It saves a provisional question and exception in the case language. The structured calculation stays in the source case. The returned note ID identifies the question.

**Sharing** is optional. Using the lesson across cases requires explicit `share_until` on both parent notes and the lesson, within their validity windows. A shared parent note is itself visible to matching local cases. Only use sanitized summaries suitable for that audience. Keep private cases unshared. Withdrawing either parent removes the lesson from recall. Deleting its lineage also removes the associated arithmetic.

## Check a different bid

Use a second case with the same scope and purpose. Supply the actual current version and the ID returned by the prior review. All dates in these examples are placeholders. Replace them with real times before use.

```json
{"op":"lesson","action":"check","case_id":"NEW_CASE","if_version":1,
 "lesson_id":"LESSON_NOTE_ID","bid":"bid-2","unit":"rial","exposure":200,"reserve":0,
 "warranty_from":"2028-01-01T00:00Z","warranty_until":"2029-01-01T00:00Z"}
```

The check uses the new exposure. The old invoice amount is never copied into the bid. Without a reviewed policy the result gives no insurance credit. A 200-rial exposure with no reserve leaves a 200-rial shortfall.

To account for coverage, register an observed alias in the second case. Confirm only after checking the actual policy, period, bid, exclusions, amount and payout terms. The first successful coverage write also upgrades to schema 11.

```json
{"op":"lesson","action":"coverage","case_id":"NEW_CASE","if_version":2,"save_local":true,
 "source_id":"policy-2","bid":"bid-2","unit":"rial","exposure":200,
 "starts":"2026-01-01T00:00Z","through":"2029-01-01T00:00Z",
 "payout_limit":140,"deductible":50,"confirm":"reviewed-coverage"}
```

Repeat the check with the updated version and `policy_id` set to the returned coverage note ID. Both periods use inclusive starts and exclusive ends. The policy must already be in force and cover the entire warranty interval. The local calculation assumes a single covered loss, no prior exhaustion, and a payout cap applied after the deductible. Recovery is the smaller of 140 and 200 − 50. A 10-rial reserve then leaves 50 uncovered. A 200-rial cap with no deductible would cover the full declared exposure.

The operator supplies the terms. No provider or insurer is contacted. This does not model delayed reimbursement, multiple claims, aggregate caps or other bid risks. A covered result applies only to the named exposure. The lesson remains provisional and can be withdrawn.

## Local experience review

Use one JSON request per `strategist.py case` call. Supply `op:"experience"`, the current `case_id` and an action. Each write requires `save_local:true` and `if_version`. Reads reconstruct from current permissions inside a single transaction.

- **debrief** takes a forecast `cohort` and optional `known_at`. Inspect the pre-action evidence identifiers, dates and provenance, dated objectives, choice versus actual action, outcome, forecast losses and review triggers. Retrieve permitted original wording with the owner's local view. The summary attributes no causal effect or council credit. A change of objective, evidence, expiry, consent, settlement regime, action or observation calls for review. Re-running the query creates no record or reminder.
- **observe** takes an unused registered observed `source_id`, `confirm:"review-execution"` and an `execution` object like the one below. It binds the actual action revision of an observed cohort. Check the original logs and declared value first. Conflicting accounts withhold the execution summary. Withdraw an incorrect account and use a new source. Correction of the action requires fresh evidence. Execution records and their descendants stay out of ordinary recall and handoff.
- **handoffs** accepts `opportunities` (distinct observed source aliases), `denominator` and `threshold_hours`. Use admitted outcomes or counterexamples tagged `handoff`. Each body is JSON with opaque `project`, `vendor`, `team`, and zoned `ready` and `received` timestamps. Count one opportunity per project. Declare missing projects in the denominator. The check compares elapsed hours, groups missed deadlines and identifies timely controls. For a private provisional question register a derived `source_id` with all these parents, add `valid_until`, `confirm:"review-handoffs"` and the write fields. A shared vendor limits the pattern. No count establishes causation.
- **extraction** takes `mechanism:"comparable-growth"`, `format:"pdf"` or `"html"` and the existing [growth request](source-review.md) in `report`. The PDF path blocks missing footnotes. To register a verified sign reversal, include the write fields and `confirm:"record-missed-footnote"`. Only a fixed failure code goes into the local note. A clean HTML table can declare `coverage:"complete_no_notes"` only after review, with zero exclusions and a null footnote. No document parser or skill update runs.

```json
{"assigned":10,"delivered":5,"exposed":5,"executed":5,"supply_checked":false,"rival_closed":true,"stalled_regions":[],"realized":100,"unit":"toman","at":"2026-12-05T12:00Z","event":"sale","cohort":"december"}
```

A positive return after a competitor closure leaves a missed supply check open. Recheck a comparable period with reliable supply before attributing incremental value. An incomplete rollout calls for a delivery audit. Even full receipt can leave a region-specific dependency. Check the population and selection process before interpreting any difference as an effect.

## Compare recall with current facts · S029 and S100

Use two distinct, reviewed observed roots, an `outcome` and a `counterexample`. Tag both `price-response` or both `supplier-switch`. Register a derived source with exactly those parents. Review the mechanism, applicability, adverse example and permitted audience. Confirm only when the episode records a damaging price response or an interruption due to missing certification, respectively. The operator verifies the narrative and its limits. The program checks identity, admission, scope, dates and permissions. It cannot infer truth from prose.

```json
{"op":"experience","action":"candidate","case_id":"SOURCE","if_version":6,"save_local":true,"confirm":"review-question","mechanism":"price-response","episode":"prior","counterexample":"control","source_id":"question","valid_until":"2030-01-01T00:00Z","share_until":"2029-01-01T00:00Z"}
```

All three notes need explicit, current sharing for reuse in a different case with matching scope and purpose. Keep private details out of shared notes. The note records the date of review, expiry and exception. Revoke the derived source for harm or a scope change. Withdraw a parent if its evidence changes. No rule is promoted.

```json
{"op":"experience","action":"transfer","case_id":"TARGET","if_version":1,"mechanism":"price-response","lesson_id":"NOTE_ID","facts":{"unit":"rial","gain":10,"loss_if_copied":20,"copy_gain":8,"copy_cost":9}}
```

The current screen considers positive standalone gain. The episode screen tests a repeat of the loss regardless of feasibility. The scoped question tests that loss only if copying could pay for itself. For `supplier-switch` use `facts:{"certificate_verified":true}`. The episode always requests another check. The scoped question avoids repetition when verified. The checks use declared facts, with no keyword or identity inference. An unresolved local constraint or weekly veto holds every arm. Recheck under the current version after any edit. Missing or withdrawn evidence yields no augmented screens. Only the local operator receives references. Never forward the entire output as a solver packet.

Run `python3 -B -m review.transfer_trial` on a private JSON object with `registry` and `results` arrays. Register a family, language and list of relevant opaque IDs or null for each pair. A result has the same family and language plus `arms` with `current`, `episode` and `scoped`. Every available arm needs an ordered `retrieved` list and boolean labels for `correct`, `obsolete`, `irrelevant`, `counterexample`, `disclosure` and `critical`. Use null for a missing arm. The [trial protocol](experience-trial.md) requires independent judgment. This descriptive scorer retains the simple baseline.

A new observation, outcome or counterexample in the source case under `price-response`, `supplier-switch` or `handoff` suspends earlier tracked questions for that mechanism and their descendants, including on supported restore. Inspect the new evidence and register a fresh candidate. Repeating a review alone never grants permission. If a restored view reports `corrections_missing`, reconcile the missing revisions before preparing a brief or applying an old ranking.
