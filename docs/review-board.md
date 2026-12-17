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

## Run isolated calculation panels

The separate `panel` operation uses the [bounded local wave](jobs.md#execute-a-local-wave). It starts fresh interpreters. Each first pass sees the common constraints and a single structured record. No worker receives case text, database handles, peer endorsements or role tokens. Use only declared comparable evidence with opaque source and origin aliases. The owner is trusted and can inspect the local journal.

```json
{"op":"panel","panel":"payment","case_id":"CASE_ID","if_version":1,"save_local":true,
 "constraints":{"buyer":"A","runway":80},
 "records":[{"id":"memo","family":"sales","kind":"summary","buyer":"A","days":60},
            {"id":"copy","family":"sales","kind":"summary","buyer":"A","days":60},
            {"id":"signed","family":"legal","kind":"amendment","buyer":"A","days":90}]}
```

The controller waits for all required receipts. It targets each distinct contrary payment premise and passes the actual cited finding to the challenger. A fresh worker reconstructs the original check with the returned challenge. The result labels this reconstruction. Identical terms and scope trigger no disagreement. Incomplete panels withhold synthesis. Replay the same request to reuse completed jobs and process queued ones before their deadlines. Check status and reconcile interrupted attempts first. Changed evidence requires a new review. Advance the case when updating a decision. Inputs are supplied by the owner on every replay. The register cannot establish source authenticity.

The owner receives a chain of job IDs, process receipts, input digests, findings and targets. Recheck any weekly veto before acting. Calculations share code and assumptions. They provide no independent human or model judgment. `independent_review` and `decision_authorized` stay false. See [panel tests](../review/test_panel.py) for ledger reconciliation, service notice rights, equipment alternatives, risk triggers, market contributions and an unavailable route. Use matching periods and whole rials, or months for service. The equipment comparison assumes declared full costs and equivalent service. The notice check assumes a valid notice exercises the specified break.
