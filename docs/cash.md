# Replay one dated cash scenario

After [initialization](local-journal.md#run-locally), supply one opening balance, one protected floor and a list of obligations. This command runs locally without saving the request. Use whole base units throughout. Declare the conversion for the specific denomination and dates. The example uses ten rials per toman as an explicit scenario assumption.

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"cash", "opening_at":"2026-04-01T00:00Z", "as_of":"2026-04-01T00:01Z",
  "rials_per_toman":10, "unit":"toman", "opening":460000000, "floor":350000000,
  "obligations":[
    {"id":"sale", "unit":"toman", "total":100000000, "events":[
      {"id":"collection", "at":"2026-04-28T12:00Z", "amount":100000000, "stage":"projected"}
    ]},
    {"id":"equipment", "unit":"rial", "total":-850000000, "events":[
      {"id":"wire", "at":"2026-04-01T12:00Z", "amount":-850000000, "stage":"projected"}
    ]},
    {"id":"expenses", "unit":"toman", "total":-30000000, "events":[
      {"id":"rent", "at":"2026-04-17T12:00Z", "amount":-30000000, "stage":"projected"}
    ]}
  ]
}
JSON
```

All returned amounts are **rials**. The first breach is rent, with a projected shortfall of 50,000,000 rials. To test an earlier receipt, split the sale into 10,000,000 toman on April 15 and 90,000,000 on April 28. Give each event a distinct ID. The minimum rises to 3,550,000,000 rials. Closing cash stays at 4,450,000,000 rials.

- Start with cash available at `opening_at`. Each obligation's total covers only the period after opening. Negative values are payments. Use positive values for receipts. Keep advances and remainders against one obligation. Identify transfers consistently across the request.
- A `settlement` must occur after opening and by `as_of`. Only these events change `settled_balance`. Use `projected` for explicitly assumed future cash movements. Replace projections with actual settlements or reschedule them when advancing the cutoff.
- A `quote`, `contract`, `invoice` or `acceptance` alone never moves cash. The output lists their IDs under `ignored`. Any balance without a cash event appears in `unallocated`. Resolve missing payments before relying on the scenario.
- The timeline orders events by UTC time and places payments before receipts in a tie. The minimum includes opening cash. The first breach is the first event below the floor, or `opening` if already below it. A zero shortfall covers only the supplied movements.
- Check `floor_status` before using the numbers. Any unscheduled remainder makes the status `incomplete`, even if scheduled cash shows zero shortfall. `unscheduled_outflows` totals the undated payments in rials without offsetting them against undated income. A fully dated scenario returns `breach` or `covered`. Future receipts still depend on the stated assumptions.
- This calculation cannot confirm settlements, detect the same obligation under different IDs, infer holidays or select a suitable denomination. Check original evidence and rerun alternative dates separately.

## Dated settlement review · S028

Use `strategist.py case` with an initialized private home. First admit each local contract or notice as a distinct [tracked observation](lineage.md) tagged `settlement`. Use aliases and the current lock. The first successful plan or notice upgrades to schema 16. The following synthetic requests illustrate the fields. Update the version after each admission and write.

```json
{"op":"settlement","action":"plan","case_id":"CASE","if_version":3,"save_local":true,"confirm":"review-contract","source_id":"contract-A","group":"retail","contract":"A","accepted_at":"2026-12-03T12:00Z","payable_at":"2026-12-06T15:00Z","unit":"toman","opening":12,"incoming":20,"payment":15,"floor":5,"rials_per_toman":10}
```

```json
{"op":"settlement","action":"notice","case_id":"CASE","if_version":6,"save_local":true,"confirm":"approve-notice","source_id":"terms-B","group":"retail","effective":"2026-12-02T00:00Z","until":"2027-01-01T00:00Z","grandfathered":["B"],"calendar":{"2026-12-03":true,"2026-12-04":false,"2026-12-05":false,"2026-12-06":true,"2026-12-07":false,"2026-12-08":true,"2026-12-09":true,"2026-12-10":true},"cutoff_hour":12}
```

Read with `{"op":"settlement","action":"review","case_id":"CASE"}`. Add `known_at` to reproduce an earlier projection. Corrections use fresh evidence and `replaces` naming the prior source in the same scope. Dates use UTC. Supply a business calendar translated to this convention. A closed date or acceptance at or after cutoff rolls processing to the next open day. Three open days after processing, at the same UTC time, replace 24 elapsed hours. Applicability uses the acceptance instant in the half-open notice window. Unlisted calendar days, null exception lists or conflicting results hold the exposed plan. An explicitly grandfathered contract keeps 24 hours.

These are isolated projections from each declared opening balance, never proof of settlement or a pooled liquidity assessment. Each plan compares one receipt and payment. Generic settlement lessons and derived recommendations are suspended during the notice or a pending affected payment. The owner can inspect historical notes. Withdrawal still takes precedence. Erasing a dependency removes its structured payload and blocks the incomplete register. Rebuild independently in a new case or recover the current authorized journal for lost writes.

An unavailable contract contributes to `withheld_plans` and sets `review_required`. Even a historical report omits its alias and amounts. Unrelated approved contracts remain visible. Missing notice permission holds the applicable screen.

A receiving case with a current notice also suppresses imported generic settlement lessons and their tracked summaries before selection. This changes neither the originating case's history nor other recipients' terms. Recheck permissions and validity on every read, including after the notice expires.
