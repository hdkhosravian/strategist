# Local improvement operations

Use a disposable home outside the checkout. Run `python3 -B strategist.py --home PATH init`, create a synthetic case as in [the journal guide](local-journal.md), then send one JSON object per invocation to `python3 -B strategist.py --home PATH case`.

Every request here needs `op="improvement"`, case_id, if_version, save_local=true and a fresh opaque ref per grant or trial. Use that same ref throughout. Keep identity names free of personal information. No background job runs.

* authorize takes confirm=local-review, kind=deadline or feed, source, due, lock, expires and attempts (1–128). Use ISO dates with zone. Due is the earliest check, lock ends the decision and expires ends the permission. Permission must extend beyond lock for remedy review.
* check takes available=false for an outage, true for a successful manual observation. A feed observation also needs source, origin, stage, occurred, published, known and a signed integer value in a fixed unit. Bind one decision and transaction scope to the grant. Use a stable original publication ID across publishers and translations. Stage is announcement, implementation, enforcement, transaction, execution or settlement. Only a later publication can supersede an earlier one. Conflicts need manual investigation. Every attempted observation uses one check.
* status reads receipts. ack takes the integer receipt number. cancel and withdraw erase the local payload. Never treat a review as permission to act. See [recovery](adr/0011-improvement.md).
