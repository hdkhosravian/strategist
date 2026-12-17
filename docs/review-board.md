# Sealed payment review

This is a local rehearsal for one trusted operator. It cannot authenticate a person, prove three independent model runs or verify a contract. Use synthetic aliases. No text goes to Hermes. See [ADR 0004](adr/0004-local-review.md).

The first successful open upgrades a private [journal](local-journal.md) to schema 7, preserving earlier job and provider records. Older launchers reject it. Test on a private copy first. A whole-case deletion cascades to the board. The journal stores the structured register, timing, anonymous slot identifiers, token digests and citations. Keep the tokens private.

Send one JSON object per invocation to `python3 -B strategist.py case` via standard input.

```json
{"op":"board","action":"open","case_id":"CASE_ID","if_version":1,"save_local":true,"buyer":"A","runway":80,
 "sources":[{"id":"memo","family":"sales","kind":"summary","buyer":"A","days":60},
            {"id":"copy","family":"sales","kind":"summary","buyer":"A","days":60},
            {"id":"signed","family":"legal","kind":"amendment","buyer":"A","days":90}]}
```

Open returns three random tokens once. Keep each with its assigned reviewer. Each slot can submit one citation. A source alias represents the entire frozen claim, including buyer and days. The case version, purpose and board constrain the exercise. After 20 minutes or a case change the board stops serving findings. Start a fresh board for changed inputs or lost tokens.

```json
{"op":"board","action":"submit","case_id":"CASE_ID","board_id":"BOARD_ID","token":"TOKEN","source":"memo"}
```

Use `status` with the same case and board IDs, omitting token and source. No claim is shown before the third submission. The operator can inspect their own database directly, so the seal only applies to this interface.
