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

## Object and reply

After all submissions the response includes anonymous claims, the register, exchange and a conditional calculation. Send an objection against a specific claim and use its returned message ID for the reply.

```json
{"op":"board","action":"object","case_id":"CASE_ID","board_id":"BOARD_ID","token":"CHALLENGER_TOKEN","target":"CLAIM_ID","source":"signed"}
```

```json
{"op":"board","action":"reply","case_id":"CASE_ID","board_id":"BOARD_ID","token":"CLAIM_AUTHOR_TOKEN","target":"OBJECTION_ID","source":"signed"}
```

Only a different slot can challenge a claim. Only the original slot can answer. A reply cites the terms it supports. A claim stays in the record even after its author changes position. One exchange can cover copies with identical family, buyer, record kind and days. Distinct contrary premises need separate checks. No objection is required for agreement on applicable terms.

This narrow fixture assumes one contract, cutoff and payment trigger. An amendment means a declared signed change. A different buyer excludes it, while a null buyer blocks resolution. Conflicting applicable amendments also block resolution. Applicable summaries serve as a provisional fallback when no amendment applies. The calculation checks the whole register, including overlooked amendments. With the example inputs, a 90-day term exceeds 80 days of runway by ten days. Repeat on a fresh board with buyer B on the amendment to see the exclusion. A within-runway result is only a comparison of days.
