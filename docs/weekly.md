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
