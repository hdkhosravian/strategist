# Phase 1 · Case and recall

The [delivery gate](plan/Strategist-Plan.md#delivery-and-decision-gates) requires S012–S015 across sessions, consent, correction, expiry and verified deletion status. PR 02 and PR 03 add conflict handling, bilingual intake and selective recall. The original evaluation archive assigns 16 stories to Phase 1, seven of them engineering gaps. This review covers the local, single-owner workflow. The archive and its unrun live ratings stay unchanged.

**Before opening a journal**, read [Recovery and compatibility](#recovery-and-compatibility). Use a disposable home for the examples. Do not copy real data into tests.

## Acceptance record

| Stories | Behavior exercised |
|---|---|
| S011 | A May exception ends without replacing the standing cap. A June correction leaves the May replay intact. |
| S012 | Check the household debt rule from a named business case. Ask about an unknown guarantee. Separate company borrowing and reopen exposure when a personal guarantee appears. |
| S013 | A Persian course conflicts with an explicitly protected interval even across unrelated subjects. An adjacent interval is clear of that conflict. Optional attendance changes the next check to the recording. |
| S014 | Withdraw an interview and dependent summary, then erase them. Compare counts, reopen a pre-deletion database with the current revocation history, and verify that deleted notes stay absent. Reject missing or stale protection. |
| S015 | A March 6 replay retains the 30-day term and recommendation. A March 12 retrospective for March 6 shows the 90-day term effective March 2 alongside the original recommendation. |
| S016, S019 | Keep beliefs distinct from contrary observations. Omit an unrelated failure during renewal review and select only the approved cash-freeze record when relevant. The human reviewer still assesses buying authority, service risk, cancellation rights and changes in priorities. |
| S017 | Release a single approved public observation under a public source ID. A different case with the same scope gets nothing. Record the check and omitted categories. A correction invalidates the grant. |
| S018 | Reject stale edits in either arrival order. Retain the 50 and 110 branches, request authority and preserve 50 as the protective limit. Apply distinct scopes when clarified. |
| S071, S072, S074, S076, S078, S080 | Test all four choices, skip and revised answers in English and Persian. Preserve “after acceptance”, distinguish budget from signature, test service guarantees, offer a third option and allow a no-spend path. |
| S092 | Verify the exact bytes of a two-field local export. Reject identifying data declarations, raw handoff, remote destinations, changed selections and duplicate releases. Test an optional Hermes stdin receipt separately with a mocked subprocess. |

Run these checks from the repository root. The [Phase 1 tests](../review/test_phase1.py) include a fresh CLI process for each step of the four gate scenarios. Deterministic clock tests cover the original March timeline.

```sh
python3 -B -m unittest review.test_phase1 review.test_ledger review.test_lineage review.test_brief review.test_handoff
python3 -B examples/local_case.py
python3 -B -m unittest discover -s review
```

For the full historical and current suites use the [pinned Hermes interpreter](phase-0.md#repeat-the-checks). The tests establish local behavior using synthetic data. They cannot establish live model judgment, external deletion, or provider delivery.

**Verified from base `4433c12`.** The pinned Hermes v1.0.4 environment on Python 3.14 passed all 234 current tests, all 20 original tests and the 32-branch replay. Python 3.10 through 3.13 each passed 233 and skipped only the optional Hermes integration. All five Node tests and all six offline examples passed. A disposable journal created with the previous launcher retained its Persian question and constraint through first open and upgrade from schema 3 to 12.

## Recovery and compatibility

The first open adds a recovery cursor to the main database and creates an owner-only `revocations.sqlite3` in the home directory, outside `private/`. Keep both files on one local filesystem using SQLite DELETE journal mode. The write lock and attached-database transaction coordinate the change and its recovery marker. The protection file contains opaque IDs, hashed source references, action types, times and versions. Treat this metadata as sensitive. It contains no note bodies. The first successful continuity grant, logged check or terms export upgrades the journal to schema 12. Earlier clients cannot enforce recovery and must not be used on this home.

1. Before upgrading, close all journal processes. Test on a private copy. Keep a protected, current copy of the revocation file separately from historical journal backups.
2. To restore a protected snapshot in place, stop all clients and preserve the current files. Restore only `private/council.sqlite3` from a consistent closed snapshot of this journal. Keep the **latest** `revocations.sqlite3`. Reopen with this version. Pending deletion and withdrawal actions are applied before any case data is returned. Corrections revoke older sharing without reconstructing the corrected prose.
3. Review the inventory and current limits before resuming work. A restored journal still lacks later facts and may contain obsolete owner-only data. Reconcile manually. Do not resume old jobs or repeat exports based on missing receipts.
4. A missing, mismatched or older protection file for a marked journal blocks access. Recover the matching current file offline. A snapshot from before the cursor was installed requires offline reconciliation. Rolling back both files together or opening an unmarked copy elsewhere cannot be detected locally.

Use [lineage](lineage.md) for dependent summaries. Withdrawal hides tracked descendants even during historical replay and retains local data for audit. Forgetting deletes the selected records and reports removed and remaining counts, including notes, revisions and applicable local metadata. The FTS index exists only during a search. No embeddings are created. Unlinked copies, backups, logs, remote records and prior exports require separate verification. The local receipt covers logical database deletion only.

## Narrow permissions

Use the [journal CLI](local-journal.md#run-locally) with one JSON request per invocation. Substitute the current case IDs, note ID, version, times and expiry. The owner selects the recipient case and its fixed purpose. These checks do not broaden ordinary tag-based recall.

Start with a current case-only constraint. The owner must explicitly classify the rule. A business question alone cannot grant access.

```json
{"op":"continuity","action":"grant","case_id":"SOURCE","if_version":2,"note_id":"NOTE","recipient":"TARGET","topic":"household","rule":"household_no_debt","expires_at":"2030-01-01T00:00Z","confirm":"share-household","save_local":true}
```

```json
{"op":"continuity","action":"check","case_id":"TARGET","topic":"household","personal_guarantee":null,"save_local":true}
```

Use a boolean once the guarantee is known. A check saves access metadata only. A missing match gives no assurance that an action is safe. For either alternate topic use the same common fields, replacing the household rule and guarantee with the following fields.

| Topic | Grant | Check |
|---|---|---|
| `calendar` | `confirm` = `share-calendar` and a protected `window` on a constraint | Proposed `window` and boolean `attendance_required`. Both windows use `{"start":"2029-03-06T18:00+03:30","end":"2029-03-06T20:00+03:30"}` format. Only an overlap decision is returned. |
| `public` | `confirm` = `share-public` and `public_id` on a single-field observation | The same `public_id`. Each approved body is returned in full. Keep private details in separate notes. The owner verifies publication and source identity. |

The journal rejects tracked sources, supplier terms and active whole-note sharing for narrow grants. Use `action=permissions` on the source to inspect grants and expiry. Use `action=log` on the recipient to inspect times, topics, match counts and omitted categories. Revising a note cancels its grants. To revoke just one, use its returned ID.

```json
{"op":"continuity","action":"revoke","case_id":"SOURCE","if_version":3,"grant_id":"GRANT","confirm":"revoke-grant","save_local":true}
```

## Concurrent budget edits

Supply two owner-reviewed proposals in the same whole unit. Start with a standing constraint whose body is a nonnegative integer string. Use the common case version before the edits as `base_version` and the current lock as `if_version`. At most one proposal may already have been written since the base.

```json
{"op":"budget","case_id":"CASE","note_id":"NOTE","base_version":2,"if_version":3,"save_local":true,"proposals":[{"scope":"all","limit":50},{"scope":"all","limit":110}]}
```

The operation saves a local constraint revision. For competing values in one scope, hold the exposed choice and ask which edit has authority. To record a scope clarification, resubmit the same amounts with one revised project scope, the same base and the returned version. If both limits bind, respect the tighter one. Use an explicit owner revision to settle a disputed single limit. No device sync or authority inference takes place.

## Supplier terms and receipts

Use a dedicated observation with mechanism `supplier-terms`. Its body is a JSON string containing an integer `days` from 0 to 365 and `trigger` equal to `delivery` or `acceptance`. Extra fields stay local. The owner must assess whether even the two selected values identify the party. Stop if uncertain. No cloud route is enabled for this operation.

```json
{"op":"terms","action":"preview","case_id":"CASE","note_id":"NOTE","destination":"local-review","identifying":false,"expires_at":"2030-01-01T00:00Z"}
```

Inspect the payload. For a local copy, change the action to `export`, include the returned `digest`, `confirm` = `export-local-terms` and `save_local` = true. Protect stdout. The receipt is committed before output, so an interrupted write may leave a receipt without a complete file. Compare its SHA-256 and length against the actual UTF-8 bytes including the final newline. Inspect with `{"op":"terms","action":"receipts","case_id":"CASE"}`. Receipts record authorization for local release. A separate [Hermes handoff](local-journal.md#send-a-reviewed-brief-to-hermes) can report the input supplied to the subprocess. Neither proves receipt by a provider.
