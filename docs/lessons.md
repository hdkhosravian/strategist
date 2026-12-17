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
