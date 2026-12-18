# Offline provider rehearsal

Use a disposable home with synthetic cases. The [design decision](adr/0003-provider-simulation.md) explains the trust boundary. This interface cannot dispatch live work. It uses fictional credits. The two basic routes handle digests only. An optional reviewed route checks an owner-selected projection locally.

## Start and reserve

Send one JSON object per invocation to `python3 -B strategist.py case`. Initialize a [separate home](hermes.md) and [create a case](local-journal.md) first. The first successful start upgrades schema 3 or 4 to **5**, including local job support. Earlier launchers reject this schema. Ordinary job submission alone still uses version 4. Do not test upgrades in an owner journal.

```json
{"op":"provider_sim","action":"start","run_id":"pilot","call_limit":3,"credit_limit":70,"seconds":100,"save_local":true,"confirm":"simulate-only"}
```

Only one run may be open in a journal. The ID is an opaque local alias. Repeating the start returns current accounting without refreshing limits or the deadline. The supported bounds are 1–12 model calls, 1–1,000,000,000 credits and 1–1,200 seconds of wall time, including idle time. Time is checked on job and simulation requests. There is no background timer.

```json
{"op":"provider_sim","action":"reserve","run_id":"pilot","case_id":"CASE_ID","if_version":1,"task":"countercheck","route":"sim-retry","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","save_local":true}
```

Replace the placeholder digest with the lowercase SHA-256 of your synthetic brief. The basic routes accept only a digest, so they cannot check the content itself. The case version, task, route and digest bind the reservation. `sim-single` holds one call at 30 credits. `sim-retry` holds two at 20 each. Hidden usage and other routes are refused. Reservations and active [local jobs](jobs.md) share three slots across cases. Retry the identical reserve request to reconsider a queued task after capacity or budget becomes available. A changed route or digest needs a new task.

Use `status` with `run_id` for aggregate usage. Include `case_id` and `task_id` (the returned `task.id`) to inspect one task. Use `cancel` with those three IDs to withdraw one reservation, or `stop` with the run ID to close the run. Editing a case invalidates earlier reservations at the next check. Use a fresh run ID for a separately approved budget.

## Simulate a lost response and settle usage

The first successful simulated dispatch opts into **schema 6**. Use the same identifiers from the reservation. Repeat the exact route and digest. An attempt ID becomes durable before any provider observation. Losing the response requires a status lookup, never blind redispatch.

```json
{"op":"provider_sim","action":"dispatch","run_id":"pilot","case_id":"CASE_ID","task_id":"TASK_ID","route":"sim-retry","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","confirm":"simulate-dispatch","scenario":"retried"}
```

All following actions require the run, case and task IDs. Both `ack` and `publish` additionally require `attempt_id` from `attempt.id`. They advance the offline fixture. No data leaves the journal.

1. Optionally `ack` the dispatch. The state stays `unknown`. Call `reconcile` before publishing a receipt to reproduce an outage. The slot, calls and credits remain reserved.
2. Use `publish` to make the scripted provider record available. Duplicate acknowledgements and publications return `observation=duplicate` without changing the original record. Reconcile the original attempt after a lost response. The scenario is fixed at dispatch. No caller-supplied result, price or usage record is accepted.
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

## Rehearse a time-limited, reviewed brief

The second part of the example uses the **sim-reviewed** route. It binds a one-call, 30-credit reservation to a projection from [eligible journal notes](local-journal.md). Start a new run, then use the following template. Replace the placeholders and supply a future expiry. This is a local `case` operation.

```json
{"op":"provider_sim","action":"preview","run_id":"consent","case_id":"CASE_ID","task":"permission",
 "selection":{"question":"Is the approval transferable?","note_ids":["NOTE_ID"],
              "mechanisms":["signature"],"expires_at":"YYYY-MM-DDTHH:MM:SSZ"}}
```

1. Review the projected prompt locally. It includes the supplied question, language and selected note content. It can contain sensitive text. The digest also binds the target case version, selected revisions, expiry, run, task and fixed reviewer route. A simulation preview cannot authorize `advise`.
2. Reserve with the same run, case and task, route `sim-reviewed`, the preview digest, current case version and explicit local saving. Dispatch using `scenario: delivered`, the exact digest and route, the same `selection` object and `confirm: simulate-dispatch`. A changed selection blocks dispatch. When a confirmed request matches the reserved route and digest but the supplied brief has expired or a selected note is unavailable, the controller cancels that reservation. This cancellation survives clock rollback. Use a fresh preview and task for a new authorization.
3. Publish the synthetic receipt using only identifiers. Supply the original `selection` again on every `reconcile` for this route. Missing, changed, revoked or expired selections disqualify a pending reply. An otherwise matching receipt still settles the simulated charges. Use `status` for inspection without a permission decision.

Only the preview returns the prompt. The controller does not persist it or supply it to the provider double. Source notes retain their existing journal lifecycle. Checks use the local clock at dispatch and reconciliation. There is no continuous monitoring, retroactive recall or authentication of an external recipient.

## Check a synthetic treasury reply · S037

The third part of [the example](../examples/provider_recovery.py) replays a cash warning even though the submitted fixture lacks required fields. The [pinned Hermes child result builder](https://github.com/NousResearch/hermes-agent/blob/3158e0779add50282a6fa69e16e4eb2a26a9a623/agent/subagents/child_run.py#L738-L807) can label a response completed while reporting truncation or a failed output schema. A completion flag alone cannot validate a conclusion.

1. For a basic route, use the SHA-256 digest of the original [cash request](cash.md) computed by `council.roles.digest("treasurer", cash)`. Reserve, dispatch, publish and reconcile as above.
2. Submit `action: check_reply` with run, case and task IDs, the unchanged `cash` object and a synthetic `reply` object. This checks the contract locally. It cannot create a receipt, replace a result or supply an independent opinion. A changed schedule, stale case, missing settlement or unsupported route fails before comparison.
3. Inspect `check.local` for the minimum, first floor breach and timestamp, closing balance and shortfall in rials. A malformed response can still point to a real problem. A floor that is covered under the supplied schedule cannot rule out omitted obligations. Incomplete schedules cannot establish coverage.

The reduced fixture requires exactly `status` and `exit_reason` set to `completed`, `truncated` false, `schema_valid` true, integer `api_calls` matching the receipt, `route` with the exact label, provider `simulated` and model `fixture-v1`, plus `summary` as a JSON string. The summary contains `task_id`, `attempt_id`, `digest`, role `treasurer` and the four local result fields under `result` (unit, floor_status, closing and shortfall). See [positive and adverse fixtures](../review/test_provider_sim.py). The controller never saves the submitted text. Quarantine requires manual review. A consistent fixture proves agreement with the calculation only. The controller does not parse general prose, authenticate workers or accept native Hermes transcripts.

## Test the pinned child result format

For a single synthetic treasury task, `check_reply` also accepts `envelope="hermes-v1.0.4"` with the native child entry shape. The [compatibility test](../review/test_provider_sim.py) invokes the pinned result builder in a disposable home with a synthetic child object. Task index zero, the named fixture backend, exact route and model, no tools, normal service tier, a bounded repair count and matching receipt usage are required. The reduced fixture checks still apply. Unexpected fields, fallback, missed steering, invalid schemas or incomplete execution quarantine the conclusion. The local calculation still reports the warning.

An unlabelled default backend cannot establish the route. Model-reported cost and usage cannot settle the ledger or prove that a paid ceiling was respected. No real provider status endpoint is configured. Keep routes with hidden usage disabled. Do not retry an uncertain paid call based on the simulation.
