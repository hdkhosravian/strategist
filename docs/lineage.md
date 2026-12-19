# Tracing sources before memory reuse

Run `python3 -B examples/lineage_review.py` for a disposable rehearsal of S030 quarantine and the S023 warranty review.

[ADR 0006](adr/0006-source-lineage.md) covers a private, single-owner journal. Use synthetic fixtures first. The first successful registration upgrades the journal to schema 10. Test on a protected copy because older launchers reject the new schema. No model or browser is invoked.

## Register aliases before writing a note

Pass one request per invocation to `python3 -B strategist.py case` through standard input. Replace the case ID and use the latest case version. Each successful registration advances that version. Use opaque case-sensitive aliases, never names, URLs, credentials or quoted content.

```json
{"op":"lineage","action":"register","case_id":"CASE_ID","if_version":1,"save_local":true,"source_id":"customer-test","origin":"synthetic","parents":[]}
```

```json
{"op":"lineage","action":"register","case_id":"CASE_ID","if_version":2,"save_local":true,"source_id":"analyst-copy","origin":"derived","parents":["customer-test"]}
```

Register an independent real interview with a new alias, origin `observed` and an empty parent list. Use `derived` with every immediate source for a repetition or inference. A synthetic source and all descendants are quarantined. Mixing in an observed parent cannot remove the quarantine.

## Inspect without exposing the notes

```json
{"op":"lineage","action":"trace","case_id":"CASE_ID","source_id":"customer-test"}
```

Use `list` with the case ID and no source ID to recover registered aliases after a restart. It includes quarantined entries that never had journal notes. Both list and trace include immediate parent aliases without bodies.

The roots are the distinct original aliases behind the selected source. The affected list contains the source and all its descendants once, even when multiple paths reach them. Aliases alone do not prove independent observations. A person can still omit provenance or retype a quote with an unrelated alias. Existing untracked notes retain their earlier behavior.

## Admit one reviewed note

Registration never saves a note body. The operator must explicitly admit each eligible source. The example assumes a newly registered observed alias named `interview-2` and case version 4. Use the actual version in the journal.

```json
{"op":"lineage","action":"admit","case_id":"CASE_ID","if_version":4,"save_local":true,"confirm":"admit-local","source_id":"interview-2","kind":"observation","mechanism":"price","body":"The buyer confirmed the quoted amount."}
```

- Observed sources can supply an observation, outcome, dissent or counterexample. Derived sources can supply a belief, dissent, recommendation or provisional lesson.
- Every parent must already have an eligible note. A derived note cannot remain valid or shared longer than any parent. Use `valid_until` and `share_until` with explicit time zones. Omit sharing to keep a note local to its case.
- A lesson requires an immediate observation or outcome parent identified by its alias in `basis`, a countercondition in `exception` and a future `valid_until`. A lesson stays provisional.
- Tracked notes are immutable. Use a new alias and fresh consent for corrected evidence. The ordinary record and revise operations reject existing tracked aliases in the case and cannot rewrite tracked notes or use them as a lesson basis.

## Withdraw or erase

Inspect the affected set first. The following action permanently excludes the selected source and all dependent notes from active and historical views, ranked recall and new brief preparation. It retains local records for audit. Withdrawal cannot retract previous exports or prompts.

```json
{"op":"lineage","action":"withdraw","case_id":"CASE_ID","if_version":5,"save_local":true,"confirm":"withdraw-source","source_id":"interview-2"}
```

For permanent local deletion, use the same fields with the latest version, action `forget` and confirmation `delete-lineage`. This removes the source, all its descendants and their notes, including mixed-origin conclusions. Unrelated parents remain. Ordinary note deletion works on a tracked leaf. Whole-case deletion includes every source in that case. Withdrawal and erasure retire affected aliases in this case. Use fresh aliases for replacement evidence. The protection file retains case-scoped digests, including for deleted tracked leaves, so an older main journal cannot make those aliases available again. The [recovery file](phase-1.md#recovery-and-compatibility) reapplies withdrawals and erasures to older protected snapshots. Backups and prior copies still require separate handling.

Current local task, simulation attempt and board message IDs cannot stand in for observed roots or forecast sources. This screens explicit references only. Re-keying or manually copying an unverified result remains an operator risk. A change of objective also excludes tracked paraphrases of the obsolete recommendation from recall. [Execution review](lessons.md#local-experience-review) uses a reserved tracked mechanism. Neither its raw record nor its tracked descendants are reusable brief material.

New quarantines also retire the alias in the protection file immediately. This covers restores before registration even when no one asked for deletion. A late synthetic declaration blocks earlier forecast reports using that alias, including baseline citations. Earlier unmarked quarantines cannot be recovered from a backup that predates them. Keep the latest paired files and compatible launcher.

An `aggregate` root is only an opaque permission for the [private scenario study](simulation.md#aggregate-customers). It cannot be admitted as a note. Registering a derivation from such a root immediately quarantines that alias and its descendants. New registrations protect these names across restores preceding registration. Always replace obsolete aggregates from freshly reviewed, permitted totals. The operator must identify dependencies and avoid storing individual descriptions.
