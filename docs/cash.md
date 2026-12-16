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
