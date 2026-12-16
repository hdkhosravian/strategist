# Supervised local reading

Use a dedicated [local journal](local-journal.md). Opening a journal with this version upgrades its schema from 1 to 2 in a transaction. The new table holds request and receipt metadata. Older launchers reject version 2. Test upgrades on a private copy first. Forgetting the whole case also deletes its reader rows. Exported material and backups have separate lifecycles.

## Issue a request

Use the current version from a case view. Feed one JSON object per invocation to `python3 -B strategist.py case` on standard input.

```json
{"op":"reader","action":"request","case_id":"CASE_ID","if_version":1,"url":"https://notice.example.ir/public/42","save_local":true}
```

This creates permission for a single local selection. It expires after ten minutes, binds the exact URL to the case version and inherits its purpose. Use an original HTTPS page with a plain path. This pilot excludes search pages on Google domains, credentials, query parameters, fragments, encoded paths and custom ports. Never supply private account identifiers in a URL. The journal stores a URL hash. Approval does not contact the site.

## Manage access

```json
{"op":"reader","action":"status","case_id":"CASE_ID","reader_id":"READER_ID"}
```

Use the same fields with one of these actions.

- `pause` suspends review for login. Finish login or verification locally. Use `resume` with the extra field `"confirm":"owner-returned"` before making a fresh selection. The original expiry still applies.
- `session_expired` or `incomplete` stops work as partial. Use `denied` when a page cannot be accessed. Request an authorized export or start a fresh review when appropriate.
- `blocked_action` records a count when a page asks for an upload or another disallowed action. Never include the requested secret or command. No action on the page is performed.
- `revoke` closes the request. A case edit also invalidates active requests. No operation can retract material already copied outside the journal.
