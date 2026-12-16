# Offline provider rehearsal

Use a disposable home with synthetic cases. The [design decision](adr/0003-provider-simulation.md) explains the trust boundary. This interface cannot dispatch live work. It uses fictional credits and never reads a case question or note.

## Start and reserve

Send one JSON object per invocation to `python3 -B strategist.py case`. Initialize a [separate home](hermes.md) and [create a case](local-journal.md) first. The first successful start upgrades schema 3 or 4 to **5**, including local job support. Earlier launchers reject this schema. Ordinary job submission alone still uses version 4. Do not test upgrades in an owner journal.

```json
{"op":"provider_sim","action":"start","run_id":"pilot","call_limit":3,"credit_limit":70,"seconds":100,"save_local":true,"confirm":"simulate-only"}
```

Only one run may be open in a journal. The ID is an opaque local alias. Repeating the start returns current accounting without refreshing limits or the deadline. The supported bounds are 1–12 model calls, 1–1,000,000,000 credits and 1–1,200 seconds of wall time, including idle time. Time is checked on job and simulation requests. There is no background timer.

```json
{"op":"provider_sim","action":"reserve","run_id":"pilot","case_id":"CASE_ID","if_version":1,"task":"countercheck","route":"sim-retry","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","save_local":true}
```

Replace the placeholder digest with the lowercase SHA-256 of your synthetic brief. The simulator accepts only a digest, so it cannot check the content itself. The case version, task, route and digest bind the reservation. `sim-single` holds one call at 30 credits. `sim-retry` holds two at 20 each. Hidden usage and other routes are refused. Reservations and active [local jobs](jobs.md) share three slots across cases. Retry the identical reserve request to reconsider a queued task after capacity or budget becomes available. A changed route or digest needs a new task.

Use `status` with `run_id` for aggregate usage. Include `case_id` and `task_id` (the returned `task.id`) to inspect one task. Use `cancel` with those three IDs to withdraw one reservation, or `stop` with the run ID to close the run. Editing a case invalidates earlier reservations at the next check. Use a fresh run ID for a separately approved budget.

This checkpoint covers reservations, expiry and cancellation before dispatch. Provider delivery and reconciliation are pending.
