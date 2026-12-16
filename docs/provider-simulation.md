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

## Simulate a lost response and settle usage

The first successful simulated dispatch opts into **schema 6**. Use the same identifiers from the reservation. Repeat the exact route and digest. An attempt ID becomes durable before any provider observation. Losing the response requires a status lookup, never blind redispatch.

```json
{"op":"provider_sim","action":"dispatch","run_id":"pilot","case_id":"CASE_ID","task_id":"TASK_ID","route":"sim-retry","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","confirm":"simulate-dispatch","scenario":"retried"}
```

All following actions require the run, case and task IDs. Both `ack` and `publish` additionally require `attempt_id` from `attempt.id`. They advance the offline fixture. No data leaves the journal.

1. Optionally `ack` the dispatch. The state stays `unknown`. Call `reconcile` before publishing a receipt to reproduce an outage. The slot, calls and credits remain reserved.
2. Use `publish` to make the scripted provider record available. Repeating publication cannot replace a receipt. The scenario is fixed at dispatch. No caller-supplied result, price or usage record is accepted.
3. Call `reconcile`. A matching terminal record settles once. A missing or mismatched receipt retains the reservation. Acknowledgement alone never provides an answer. The response always identifies independent review as missing.

| Fixture | Simulated billing | Eligible outcome |
|---|---|---|
| `delivered` | One call | Simulated completion |
| `retried` | Two calls on sim-retry only | Simulated completion after an internal retry |
| `charged_no_reply` | One call | Incomplete, no retry |
| `missing` | Confirmed zero calls | Queued again. Repeat reserve, then dispatch with `retry_of` set to the last settled attempt ID. |

Cancellation, a stopped or expired run and a newer case version block use of a pending result. They leave its reservation in place until reconciliation, then quarantine it even if billed. A new run cannot start over an unknown dispatch. Deleting a case permanently fences its local simulation and removes its tasks, attempts and receipts. Unsettled reservations become aggregate **forfeitures** for that run, distinct from verified usage. They cannot be spent again. Never infer that deleting local state cancels a real external request.

The adapter and controller share a trusted database. This experiment covers transaction boundaries, simulated billing and absence of an answer. It cannot prove a real service's idempotency, exact cost, access controls or advice quality.

## Find unresolved work after a restart

Run `python3 -B examples/provider_recovery.py` for a disposable two-case example. Each step uses a new process. The demonstration discards the dispatch response, changes a Persian decision constraint, finds the outstanding attempt and settles the late retry charges once.

Recover the case ID with the journal's scoped `inventory` if needed. Send this request without a run ID.

```json
{"op":"provider_sim","action":"pending","case_id":"CASE_ID"}
```

The response lists this case's queued, reserved and unknown tasks, including unresolved dispatches from closed runs. It omits brief digests and aliases for tasks. Inspect the returned run and task IDs with `status` before proceeding. An unknown task's `attempt_id` identifies outstanding work. A queued or reserved task may instead have a `retry_of` after a confirmed negative receipt. Never substitute one for the other. The pending list cannot establish whether a provider billed a call.
