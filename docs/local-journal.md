# Local decision journal

**Before upgrading**, read the [Phase 1 recovery instructions](phase-1.md#recovery-and-compatibility). Opening a journal adds a recovery cursor and a separate revocation history. A logged continuity check, grant or terms export upgrades the journal to schema 12.

This is the first implementation of the [engineering plan](plan/Strategist-Plan.md). It works offline with Python 3.10+ and SQLite. A single trusted owner decides what to record. The journal stores observations, recommendations, actions and outcomes separately. It can reuse a provisional lesson in another case and invalidate it when its basis changes.

## Try it without saving real information

Run from the root of the checkout.

```sh
python3 -B examples/local_case.py
python3 -B review/benchmark.py
python3 -B review/benchmark.py --brief S071
python3 -B -m unittest discover -s review
```

The example launches a fresh process for each step in a disposable home. It opens a Persian sales case and compares a sales log with a conflicting buyer record using the [evidence check](evidence.md). Both are synthetic. The [cash scenario](cash.md) shows a 200 million rial payroll gap if collection slips past payday. Neither timing is a prediction.

The example records a synthetic outcome and shares a time-limited lesson with another case. An independent example describes a queue where sales capacity could help. The unrelated lookup and the signature-only lookup after correction both return zero matches. When both topics are requested the capacity example survives the correction. The script supplies the facts and tags explicitly. It does not run independent agents.

The benchmark validates the published ZIP and embedded case files against the pinned [manifest](../review/eval/manifest.json). Use isolated solver contexts with only the emitted brief. Keep the repository, plan and answer keys out of those contexts. For adjudicated JSONL in the evaluation kit’s format, run `python3 review/benchmark.py --score /path/to/ratings.jsonl`. This version rejects duplicate unrun IDs, scores on blocked trials and incomplete review records. An empty assessment has no pass rate. Coverage is a frozen assessment of the earlier baseline.

## Run locally

Initialize a dedicated home once. Use the same `--home` before each command if you choose a custom location. Feed one UTF-8 JSON object on standard input. The output is JSON. Use a protected input file or a trusted local client for private records. Avoid entering sensitive values in shell history.

```sh
python3 strategist.py init
python3 strategist.py case <<'JSON'
{"op":"interview","language":"fa"}
JSON
python3 strategist.py case <<'JSON'
{"op":"interview","language":"fa","choice":"B"}
JSON
python3 strategist.py case <<'JSON'
{"op":"create","scope":"demo","purpose":"sales","language":"fa","question":"آیا فروشنده استخدام کنیم؟","save_local":true}
JSON
```

The interview asks one four-choice question in English or Persian. Set the optional `topic` to `sales` (default), `authority`, `referrals`, `offers`, `acceptance` or `loss`. Keep the topic and language the same when answering. Choose A through D or skip. It saves nothing. You may repeat it to revise the choice or write your own observation. Creation returns a case ID and version 1. Substitute that ID in requests below.

```json
{
  "op": "record",
  "case_id": "CASE_ID",
  "if_version": 1,
  "save_local": true,
  "kind": "observation",
  "mechanism": "signature",
  "source": "redacted loss review",
  "body": "Final approval was missing."
}
```

A successful write returns the new case version and note ID. Use the current case version for subsequent changes. A stale write fails. Read the case again and reconcile before retrying. Do not retry a write blindly after losing its response.

Use [continuity, budget and terms](phase-1.md#narrow-permissions) for a scoped check, two conflicting edits or a reviewed local export. The reserved mechanism `supplier-terms` blocks whole-note sharing and Hermes brief selection.

For explicit source dependencies, use [tracked registration and admission](lineage.md). Tracked notes require the lineage operations for withdrawal and dependent deletion. Ordinary record and revise requests retain their behavior for unrelated notes. The first successful registration enables schema 10. A [warranty review or policy record](lessons.md) enables schema 11. Test upgrades on a private copy and retain a compatible reader.

## Operations

| Operation | Input and behavior |
|---|---|
| create | Supply scope, purpose, language (en or fa), question and explicit save_local. Scope and purpose are exact ASCII identifiers up to 64 characters. Use distinct names per client and type of work. |
| inventory | Supply scope and purpose. Retrieve case IDs, creation dates, versions and note IDs including inactive ones. Note bodies and questions are omitted. |
| record | Supply the fields shown above. Optionally add valid_from, valid_until and share_until. Use YYYY-MM-DDTHH:MM with optional seconds and up to six fractional digits, followed by Z or a ±HH:MM offset. |
| revise | Submit a full replacement record with note_id, matching case, mechanism, kind and basis. Omitted sharing permission ends cross-case sharing. |
| view | Supply case_id and optionally known_at and valid_at. Returns the question, current_version for edits and applicable notes in this case. |
| recall | Same as view plus mechanisms, a list of explicit tags. Also returns eligible, explicitly shared notes matching any tag within the same scope and purpose. Empty tags return only the case’s own applicable notes. |
| forget | Supply case_id and if_version. To remove a note and its revisions supply note_id and confirm set to delete-note. To remove the whole case omit note_id and set confirm to delete-case. These operations are destructive. |

**Time semantics.** The computer assigns recorded time. By default a note applies from the write and has no end date. known_at freezes available evidence, while valid_at specifies when it applies and defaults to known_at. Start is inclusive and end exclusive. The latest known effective correction wins. An expired replacement never restores an older value. Record temporary exceptions as separate notes. The case version always reflects the current lock, even on historical reads.

**Kinds.** Use constraint, preference, observation, belief, forecast, dissent, recommendation, action, outcome, lesson or counterexample. These are owner-provided labels. No external fact checking is performed.

**Experience.** A lesson additionally requires basis_id for a current observation or outcome in the same case, an exception describing when it fails, and valid_until. Every lesson remains provisional. Correcting its basis suppresses that lesson from current recall. After reviewing the new evidence, explicitly revise the lesson to pin the new revision. Forgetting the underlying note removes its attached lessons and revisions. Unlinked copies in other notes or external stores remain outside this guarantee.

**Permission.** Each revision is case-only by default. A future share_until explicitly allows compatible local cases to retrieve the whole note, including source text, identifiers and exception. Use sanitized inputs. Expiry is enforced against the current clock, including during historical cross-case queries. Expiry is a visibility rule and does not erase stored history. Local owners can still inspect their original case. A note’s supporting record is not automatically shared.

## Search approved experience

Add `"query": "امضای قرارداد"` to recall with the relevant mechanisms. An in-memory SQLite FTS5 index ranks already permitted history by normalized words in note bodies and exceptions. It closes after the request. The default is five ranked matches. Set a positive integer `limit` to change this. The current case and eligible constraints are always retained, plus one matching counterexample if it fell outside the ranked selection. The limit therefore applies to ranked matches only. No implicit translation or semantic inference is performed. Without a query, recall retains its original tag-only behavior.

## Limits

- The local SQLite file is stored under the dedicated home at `private/council.sqlite3`. On POSIX, the home, private directory and database must be owner-only. Use OS access controls and disk encryption. The database is plaintext. This is a single-user design, without tenant authentication or isolation from processes running as the same user.
- The case command never starts Hermes or contacts a provider. The separate advise command can do both. Chat, session transcripts, OS backups, exports and other tools have separate data lifecycles. Forgetting verifies the active journal and records a local recovery marker. Restoring an older journal requires the current revocation history. Rolling back both files can restore deleted data.
- Matching uses explicit tags with case folding, Persian and Arabic digit and letter normalization and whitespace handling. It does not infer scheduling conflicts from prose. This version has no automatic memory injection into chat, autonomous lesson promotion or external research. Boards, panels and waves run deterministic local subprocesses and forecast scoring uses owner-entered outcomes; neither is an independent multi-agent exchange or a live outcome feed.
- Use this as a development pilot with synthetic cases. The public 100-case set cannot serve as a hidden release test.

## Preview a selected brief

Use the case command with the following fields. Supply your own sanitized question, the actual route identifiers, a future expiry and the selected note IDs from a current view or recall. The example uses no notes. For a shared note also include the appropriate mechanisms.

```json
{
  "op": "preview",
  "case_id": "CASE_ID",
  "note_ids": [],
  "question": "Which approval should we verify first?",
  "provider": "PROVIDER",
  "model": "MODEL",
  "expires_at": "2030-01-01T00:00:00Z"
}
```

Preview is local. It shows the exact user prompt, requested provider and model, expiry and a digest identifying this selection. The stored case question, sources, mechanism tags and record IDs are omitted. Each selected body and its lesson exception are included in full, so inspect for private details. The digest detects changes to a reviewed brief. It is not a credential or proof of authorization.

## Send a reviewed brief to Hermes

This is optional. Configure a trusted Hermes v1.0.4 installation and an eligible named provider first. The provider may charge for use and retain the prompt. The handoff requests safe mode and a single answer with only the clarify toolset. It uses the advisory instructions shown in preview, without the normal chat's skill preload, delegation, web or profile customizations. Hermes may still add its own system instructions and keep transcripts. Check the actual provider environment. The automatic provider and explicit remote gateway overrides are unsupported. The custom provider is accepted only with a `base_url` on this machine (literal `http://127.0.0.1` or `http://[::1]` with an explicit port, no credentials, query or fragment; `localhost` is refused because it can be remapped), such as the [Claude Code shim](../tools/claude-shim/README.md). The URL is part of the reviewed digest, is passed to Hermes with `--base-url` because safe mode ignores `config.yaml`, and is probed at `/models` before acceptance so a stopped endpoint does not consume the brief. The receipt then includes `base_url`. A local endpoint may still forward the prompt to a remote model.

1. Review the local preview. Check every included field and the provider, model and expiry. Choose a short expiry. Redact private text before previewing it.
2. In a protected copy of the original request change op to `advise`, set `confirm` to `send-to-hermes` and add `digest` with the reviewed digest. Keep all other inputs unchanged. Do not copy the generated prompt into the request.
3. Run `python3 strategist.py advise < /path/to/approved.json`. Use the same dedicated home as before. The separate command reconstructs the selection, checks current permissions and refuses changes. It pipes the reviewed prompt through standard input and returns the Hermes exit code. The answer is not automatically recorded in the journal.

Add `"receipt": true` to the advise request to print a local receipt to stderr after the subprocess exits. It records the requested route, start time, case version, expiry, omitted categories, exit code and SHA-256 and length of the UTF-8 prompt supplied to Hermes. Protect this metadata. It cannot verify delivery, the final provider or Hermes-added context.

This check runs at dispatch. A previously delivered prompt cannot be recalled by deleting the local record. Under the journal writer lock the controller rebuilds the selection, binds the executable path, config bytes and route overrides, and consumes each reviewed digest once. That commit is local acceptance. The protection file records possible delivery even if the child never starts, acknowledgement is lost or the case is then deleted. No lock spans the child response. After uncertainty, reconcile externally before considering a new approval. No real handoff was exercised in the audit. A later owner QA run sent one synthetic brief through the loopback shim to headless Claude Code (`docs/qa/findings.md`).

The protection file also carries a UTC high-water mark across refusals, restarts and main-only restores. A backward clock hides cross-case recall and blocks new knowledge and grants. Revocation and erasure remain available at the high-water mark. Correct the system clock and wait until the protected instant before resuming. Never lower the mark or restore both files. Prior reads from versions without clock tracking cannot be reconstructed. The tests exercise the real Hermes argument parser and stdin reader when available, with gateway execution mocked.

## Optional worker storage

[Local calculations with leases](jobs.md) opt into schema 4. Starting a [provider rehearsal](provider-simulation.md) opts into schema 5. The first simulated dispatch upgrades to schema 6. Both keep the reader and note tables. Test with disposable data and keep a compatible launcher.

## Objectives and local roundtables

Use [ADR 0008](adr/0008-phase-three.md) with a disposable copy first. A successful mandate change opts into schema 13. Each request uses `op="mandate"`, `case_id` and the current `if_version`. Record two to four local observations under mechanism `option`. Each body is a JSON string containing only nonnegative integer `cost_rial`, `retained` and positive `cohort`. Use the same cohort and period and confirm comparability yourself. The numeric checks cannot establish identity or causation.

1. Use action `change` with `objective="cost"` or `"retention"`, `confirm="set-objective"` and `save_local=true`. Default mode is private. Use the returned version for subsequent requests. Action `rank` takes ordered `note_ids`. Reverting the objective means making a new change and ranking against current observations. Reconfirm after edits. Use [weekly resume](weekly.md) where applicable.
2. For a fresh audience, use action `preview` with objective, ordered note IDs, `expires_at`, `recipients` (2 or 3) and `identifying=false` only after review. Keep identifying figures private. Repeat these fields with action `change`, `mode="roundtable"`, the preview digest, `confirm="share-local"` and `save_local=true`.
3. As the trusted owner, use action `release` once per returned `token` on the new version. Only its output packet is shareable. Keep tokens local. Action `history` is private and reports the approved fields, digest, slot numbers and releases. An expired release attempt closes that roundtable. Return to private with step 1. Existing independent grants and external copies require separate review.

## Recovery after the cross-phase audit

Use only the current writer on the pair of local databases. Maintain one protected history outside a restored main snapshot. A matching pair restored together can hide a later event. A hostile local writer, external copies and system clock authenticity are outside this guarantee. Preserve a damaged pair offline. Missing schema objects, extra triggers, gaps, cursor mismatches and foreign key faults block opening. Never synthesize a replacement protection file. Restore a known good consistent pair with the latest protection history. Recheck permissions before any new work.

An observed rollback suppresses cross-case recall and blocks knowledge writes. Correct the clock to at least the last protected observation. Cancellation and erasure remain possible. Effective dates may still be retrospective. Accepted advice digests are single use even on an uncertain child exit. Acceptance commits under the local writer lock before launching the child. Subsequent erasure cannot retract that handoff. Reconcile externally before considering a new approval.

Use a separate new path with `--home PATH init`, verify it with `--home PATH profile-status` and switch explicitly by path. Keep the prior profile for rollback. The stage copies only managed sources. It never imports owner changes, secrets, cases or permissions. An empty legacy marker permits local case access only. Structural presence, a valid manifest, hashes matching this checkout and runtime approval are separate. No runtime is approved by a local manifest. Use an owner-controlled parent directory.

CLI input is limited to one MiB, depth 32, 8192 items per container and bounded numbers. Encoded results have a 16 MiB ceiling. Ordinary journal mutations exceeding 20 seconds before publication roll back. This check is a commit limit, not a hard CPU interrupt. Emergency retirement stays available. Simulation has a separate three-second computation budget. Keep requests small.
