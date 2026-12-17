# Tracing sources before memory reuse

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

The roots are the distinct original aliases behind the selected source. The affected list contains the source and all its descendants once, even when multiple paths reach them. Aliases alone do not prove independent observations. A person can still omit provenance or retype a quote with an unrelated alias. Existing untracked notes retain their earlier behavior.
