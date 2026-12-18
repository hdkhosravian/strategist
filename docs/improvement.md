# Local improvement operations

Use a disposable home outside the checkout. Run `python3 -B strategist.py --home PATH init`, create a synthetic case as in [the journal guide](local-journal.md), then send one JSON object per invocation to `python3 -B strategist.py --home PATH case`.

Every request here needs `op="improvement"`, case_id, if_version, save_local=true and a fresh opaque ref per grant or trial. Use that same ref throughout. Keep identity names free of personal information. No background job runs.

* authorize takes confirm=local-review, kind=deadline or feed, source, due, lock, expires and attempts (1–128). Use ISO dates with zone. Due is the earliest check, lock ends the decision and expires ends the permission. Permission must extend beyond lock for remedy review.
* check takes available=false for an outage, true for a successful manual observation. A feed observation also needs source, origin, stage, occurred, published, known and a signed integer value in a fixed unit. Bind one decision and transaction scope to the grant. Use a stable original publication ID across publishers and translations. Stage is announcement, implementation, enforcement, transaction, execution or settlement. Only a later publication can supersede an earlier one. Conflicts need manual investigation. Every attempted observation uses one check.
* status reads receipts. ack takes the integer receipt number. cancel and withdraw erase the local payload. Never treat a review as permission to act. See [recovery](adr/0011-improvement.md).

## Synthetic participation pilot

Run `python3 -B examples/improvement.py` for executable request shapes. The diagnosis records the hash of an operator-held failure and verifies disagreement with the synthetic incumbent. Keep the fixture locally for reproduction. A competing cause is mandatory. The only patch replaces zero reservation values and a fixed transfer direction with the existing participation calculator. Never put source text, identifiers of people or sensitive data in a fixture.

Follow diagnose → propose_change → freeze → evaluate. The only acceptable permissions list is empty. Freeze commits the entire ordered fixture set including labels. Supply it unchanged to evaluate. An input mismatch invalidates the run. Only a shadow can accept approve with its exact receipt and confirm=synthetic-canary. This simulates the owner decision in the same single-user trust domain. No production release is available.

Use open with a session ID to pin the current arm. decide takes session and packet. audit takes language, contrary (whether contrary evidence survived) and provider_changed. Missing contrary evidence rolls back all new sessions and suspends the affected pins. Manual rollback is repeatable. invalidate takes a registered family and removes the entire comparison from consideration. withdraw discards the experiment. Keep the latest protection file through any restore. Pre-seal experiments from the initial schema 18 development commit must be discarded via case deletion or revision.

## Warning and role comparisons

Use register_warnings with confirm=synthetic-only, expires and observations as in `examples.improvement.warnings()`. Send score with the same observations and returned registration. One matched family supplies two explicit synthetic warning decisions, independent expected label, ISO deadline and availability, one common currency, loss weights, sequential timings and budget. Null means missing. Compare each role, their union, dates alone and the first role plus dates on common coverage. Equality counts as on time in the date rule. Test contracts requiring strictly earlier arrival separately. The one millisecond validator cost is assumed. Synthetic results cannot retire a role.

## Masked review and replay

To require manual synthetic grading, add reviewers (an array of three distinct opaque labels for two graders and a judge) to freeze. After a successful comparison, ballot takes reviewer and the original fixtures. Give each grader only their shuffled packets. Each grade takes reviewer and scores mapping every token to [evidence, mechanism, revision, usefulness, critical]. The four integers range from zero to two and critical is boolean. A dispute requires the judge's complete grade. A critical flag from any ballot vetoes the trial. A candidate needs at least seven points with no zero on every adjudicated item. Labels only simulate assignments. The owner can see the mapping and impersonate any role. Never grant reviewers journal access or claim independent review.

After rollback use replay with the exact session, packet and output digest from decide to compare the original pilot answer with the restored baseline. Diagnostic replay cannot reopen a suspended pin. Withdrawal, invalidation and expiry block replay.

For a feed, published means the authoritative publication time, never a repost timestamp. A later authoritative confirmation of identical terms advances the publication cutoff without generating another review. An older correction arriving afterward is superseded. A changed value at the same time requires manual resolution. Duplicate acknowledgements and lost stdout can be reconciled with status.

For synthetic attribution use audit_outputs during a pilot. Supply language, required contrary evidence IDs and four arrays of cited IDs in order (old procedure/old provider, old/new, new/old, new/new). Either new-procedure omission rolls back the pilot. The reported pattern describes co-occurrence only. The caller must independently verify the supplied citations and relevance. Optional links on negotiation fixtures identify common documents, organizations, time cohorts or templates. A shared link blocks registration. Declare all known relationships. The process cannot discover undisclosed overlap.

Withdrawal is deliberately conservative. Within one case it retires shared declared families and links and the normalized inputs of participation trials. The journal discards matching sibling records, protects their references on restore and refuses new matching registrations. Cancel stops just the selected record. Use withdraw to revoke the underlying material. Case-specific hashes do not identify renamed or paraphrased facts across unrelated cases. Do not copy materials between cases.
