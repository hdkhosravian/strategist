# Weekly capacity veto

This [S038 rehearsal](adr/0004-local-review.md) checks the total minutes in each week of one declared schedule. Use synthetic data, an opaque reference to the owner limit and an initialized [private journal](local-journal.md). A successful open upgrades to schema 8. Test on a private copy first because older launchers reject that schema.

Pass one JSON request per invocation to `python3 -B strategist.py case` on standard input. Use the actual case ID and version.

```json
{"op":"weekly","action":"open","case_id":"CASE_ID","if_version":1,"save_local":true,"confirm":"set-weekly-limit","authority":"signed-1","limit_minutes":720,"minutes":{"2026-12-07":600,"2026-12-14":720}}
```

Record the returned owner token privately. Only its hash is stored. The journal keeps each schedule and reference until case deletion. Weeks are consecutive Monday dates. Include all existing work and the proposed change, expressed in whole minutes. The system cannot detect work omitted from your totals or validate a signature. A case edit requires a fresh review under the new version.

```json
{"op":"weekly","action":"propose","case_id":"CASE_ID","if_version":1,"if_revision":1,"minutes":{"2026-12-07":840,"2026-12-14":720}}
```

The proposed 14 hours exceed the first week's 12-hour limit by 120 minutes. This records a rejected revision. Review the latest proposal using `status` with case ID and case version. Include the latest schedule revision on each change. Proposals cannot substitute a different limit or omit a week. Even a result within the limit establishes only this scheduling check. It cannot authorize action or override other constraints.

## Replay a temporary exception

For a declared change from 12 to 15 hours in the first week, provide the new authority reference and the token received at opening. Keep this token out of Git and other reviewers' inputs.

```json
{"op":"weekly","action":"amend","case_id":"CASE_ID","if_version":1,"if_revision":2,"week":"2026-12-07","limit_minutes":900,"authority":"exception-1","confirm":"amend-one-week","owner_token":"OWNER_TOKEN"}
```

The check replays the latest proposed minutes for that week alone. The following week retains its 720-minute cap. Each snapshot includes the limit revision and the revision when each week was last checked. Use `history` with case ID and case version to inspect earlier rejections. An exception can also tighten a limit. No amendment changes the proposed workload. The token is a local capability within a trusted owner's journal. It does not prove a real owner signed the change.

## Check both conditions together

```json
{"op":"weekly","action":"screen","case_id":"CASE_ID","if_version":1,"if_revision":3,"board_id":"BOARD_ID"}
```

The screen rereads one [payment review](review-board.md) and the latest weekly schedule under one lock. A stale revision is refused. Pending, expired, disputed or unfavorable payment checks block a clear result. The response keeps both blockers when both apply. Only the selected board and declared schedule are covered. Run `python3 -B examples/board_review.py` for the combined replay.

## Keep limits across case edits

An unrelated edit invalidates the screen. It cannot reset the original caps, owner token or exceptions. With the new case version, request `history` for the previous versions and their checks. Resume from the last row with the complete revised workload. The schedule revision keeps increasing. Reopen any required payment review under the current version.

```json
{"op":"weekly","action":"resume","case_id":"CASE_ID","if_version":2,"from_version":1,"if_revision":3,"minutes":{"2026-12-07":840,"2026-12-14":720},"save_local":true}
```

This preserves the original horizon. Start a separate case for a different horizon and explicitly account for overlapping commitments.

Each new revision also records a version marker in the [protection file](phase-1.md#recovery-and-compatibility). A restored journal missing that revision cannot clear or replace the schedule. Recover the current main database including the affected revision. The marker contains no workload or authority details and cannot reconstruct them.
