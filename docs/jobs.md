# Recovering interrupted local work

Run `python3 -B examples/worker_recovery.py` from the checkout. The example creates a disposable Persian case, submits 27 lot checks, stops a child process abruptly and recovers its three reservations. It corrects one lot and verifies all 26 unaffected records and the final receipt count. See [ADR 0002](adr/0002-job-recovery.md) and the [regression tests](../review/test_jobs.py).

## Scope and upgrade

The controller runs fixed calculations and structured panel checks. It cannot start a Hermes agent, call a provider, use the browser, authorize a payment or schedule unattended work. Ordinary Hermes chat and the separate `advise` command are outside this controller. For a live provider, an absent receipt in this journal says nothing about whether an external call was billed.

Use an initialized, private [journal](local-journal.md). The first successful enqueue upgrades schema 3 to 4 in the same transaction. Earlier launchers reject schema 4. Test with a protected copy before upgrading. Keep copies private and never replay recovered work from a stale backup. The journal stores case and task identifiers, a digest, timing, worker and lease metadata, events, and narrow results including units. These may be sensitive. The full calculation input stays with the caller. Use opaque aliases and avoid identifying data in units. Deleting a case removes its local jobs, events and receipts. Other copies require separate handling.

## Submit one lot

Use the current case ID and version. Pass one request on standard input to `python3 -B strategist.py case` per step. The example uses synthetic assumptions. Change the task alias for each independent check.

```json
{
  "op": "job", "action": "enqueue", "case_id": "CASE_ID",
  "if_version": 1, "task": "lot-7", "role": "decision", "save_local": true,
  "payload": {
    "op": "information", "unit": "تومان", "prior": "0.5",
    "positive_if_strong": 1, "positive_if_weak": 0,
    "strong_payoff": 80, "weak_payoff": -100, "test_cost": 5, "delay_cost": 0
  }
}
```

The `decision` role uses [information value](analysis.md). The `treasurer` role accepts a [cash scenario](cash.md). The operation is checked on enqueue and the calculation validates the complete input at delivery. An invalid calculation fails without a result. The decision summary retains choice and advantage, which is null when the test itself exceeds the loss limit. Cash summaries retain floor status, shortfall and closing balance in rials. An incomplete schedule cannot establish affordability.

## Control and recover

Every request uses `op: job`, an action and the same case ID. All actions below except list require the returned job ID. Use `job_id` for that field.

| Action | Additional fields | Effect |
|---|---|---|
| list | None | Show job metadata for this case. Polling also processes expiry across the journal. |
| status | None | Show events and receipt presence. Only a completed job exposes its calculation. |
| claim | worker | Reserve a slot for up to 60 seconds. Proceed only if this call returned a fresh lease. |
| dispatch | worker, lease, payload | Commit intent using the exact original input. |
| ack | worker, lease | Optionally record acknowledgement. No answer is available yet. |
| deliver | worker, lease, payload | Run the fixed local function and store a receipt. Repeating delivery within the active attempt reuses the receipt. |
| reconcile | None | Check the receipt and identity. Release results only for an eligible case version and attempt. |
| cancel | None | Cancel queued or leased work. For dispatched work, block delivery and reconcile before reuse. |

For the example above, a completed result has choice `test` and advantage `35` تومان. Summary output is arithmetic under supplied assumptions. It cannot count as independent expert review.

- Three active reservations share one journal. The 20-minute deadline applies to each job from enqueue. Expiry is processed on job requests, with no background process. The SQLite writer serializes local delivery.
- A lost pre-dispatch lease returns to the queue. Lost post-dispatch work becomes `unknown` and occupies a slot. Call `reconcile` before retrying. It accepts a matching receipt, waits for an active worker or invalidates a lost attempt and requeues missing local work. No old token survives requeueing.
- Repeating the original submission returns its original record. To revise one task, resubmit with `replaces` set to the current job ID. Resolve active attempts first. Editing the case itself invalidates the entire earlier version on the next job operation. Obsolete or cancelled receipts remain unavailable.
- No task inputs can select a remote route or supply a reply. The trust boundary is one owner with local database access. Worker aliases and tokens coordinate attempts within this boundary. They do not authenticate separate tenants.

During reconciliation the controller rejects duplicate reply fields and checks the direction of the decision against the exact advantage. A covered floor requires zero shortfall and a breach requires a positive shortfall. Incomplete schedules can have either. Even an incomplete schedule must report at least the deficit visible in a negative closing balance because the floor cannot be negative. These consistency checks cannot establish the truth of a plausible but altered result. The original inputs remain outside the journal.

The optional [provider rehearsal](provider-simulation.md) shares these three slots and requires an explicit upgrade to schema 5. The first simulated dispatch upgrades to schema 6. It has a separate run deadline and resource ledger.

## Execute a local wave

After enqueueing one to three distinct jobs, send `{"op":"wave","case_id":"CASE","if_version":1,"save_local":true,"assignments":[{"job_id":"JOB","payload":{}}]}` with each original payload in place of the empty object. Use [the recovery example](../examples/worker_recovery.py) for a runnable batch. This operation upgrades to schema 14. Use a disposable journal first.

Each claimed task starts a fixed Python subprocess with its own temporary directory, private pipes and no inherited provider configuration. The parent starts the children before sending inputs. The existing journal reserves at most three active slots across cases and simulated providers. Excess tasks remain queued. This is concurrency of deterministic calculations. It cannot establish independent advice. The code is trusted and the processes are not an OS sandbox. Never give workers external code or access to the owner's CLI.

Only the controller records the observed PID, wave, times and output hash after matching the nonce, PID, local route and digest and reproducing the computation. A repeated request for a completed job returns the original receipt. Compare the returned wave ID. No new computation or billing is implied. Local receipt times bound process execution. They do not measure simultaneous CPU use. Incomplete treasury schedules are quarantined. After an interruption inspect job status and reconcile under the same lease rules before retrying. No remote calls are possible here.

## Test a cold-chain reviewer before use

The [pilot](../council/specialists.py) implements the S044 role as a deterministic checklist under one case version. Its only additional operation compares certificate expiry with arrival. It has no installation, delegation, provider, browser or file-selection capability. It cannot certify real documents. A change to the checker source invalidates the pilot. Use synthetic data with schema 15 on a disposable journal.

Use `op="specialist"`, case ID, version in `if_version` and action `draft`. With only `gap="unit-only"` the response directs the operator to arithmetic. For `gap="cold-chain"`, supply `save_local=true`, `expires_at` and two or more examples of missed certification. Each example has this shape.

```json
{"family":"sample-a","input":{"transport":true,"certificate":true,"through":"2026-12-04T00:00Z","arrival":"2026-12-05T00:00Z"},"eligible":false}
```

The ordinary comparison uses transport readiness. The candidate also requires a certificate valid at arrival, with an exclusive end. Use null for the date of an absent certificate. The operator supplies independent adjudications and family labels. Never include a key inside the input. Preserve the private evaluation packet separately. The journal stores hashes and counts.

Use the returned `pilot_id` for `evaluate` with a separate set of examples. Only a strict improvement, zero harm and both positive and negative controls permit review. Overlapping inputs or family IDs fail. Confirm the returned comparison digest with `promote` and `confirm="approve-local-pilot"`. Reuse with `check` and a single unlabeled `sample` shaped like input above. Inspect with `status`. Use `retire` and `confirm="retire-pilot"` to stop. Retirement survives a supported main-database restore. See [tests](../review/test_specialists.py) for the scope, failure and rollback checks. These development cases establish no unseen performance or permission for wider deployment.

## Restore boundaries

Keep the latest [protection file](phase-1.md#recovery-and-compatibility). New dispatches, cancellations and terminal local changes leave opaque job markers. When restoring an older main database, affected existing jobs are quarantined. A lost provider dispatch, settlement, cancellation or stop marker stops restored open simulations. Outstanding unknown work still requires review. This does not reconstruct missing jobs, amounts or provider history. Never use a restore to repeat real work. Older launchers do not understand these new protection events even where the main schema did not change.

Decision receipt contract 2 preserves the original unit, timing choice and advantage, plus immediate act, abstain or tie, the blocking reason, presence of a loss limit and the conditional actions (null for impossible signals). Old compressed decisions lack a complete policy. Recalculate before relying on them. The updated exact receipt assertion retains all three historical values and checks every additional field.
