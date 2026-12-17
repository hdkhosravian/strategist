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
