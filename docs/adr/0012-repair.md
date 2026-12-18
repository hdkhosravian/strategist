# ADR 0012 · Fail closed on uncertain permission, chronology and release

Accepted for offline engineering. This supersedes conflicting operational details in ADRs 0002, 0005, 0010 and 0011. Historical checkpoints retain their original meaning.

## Decision

Use schema 18 and the existing paired SQLite commit. Keep a journal-wide knowledge clock and one-use handoff commitments in protected history. A main-only restore replays later privacy fences. The protected file also holds journal-keyed, case-scoped dependency commitments after expiry or deletion of experiment bodies. Withdrawal and contamination retire a connected component. Cancellation ends one grant. Statistical withdrawal suppresses its observation in reports. Erasure deletes local content with a separate receipt. Do not equate any of these with a correction or censoring.

Accept a dispatch once inside the writer transaction. Rebuild visibility and the selected digest at the final clock sample. Let the child run after commit. A crash in this interval can lose a send and requires reconciliation. Never retry that digest automatically. A reversed clock disables new access. The previous knowledge floor still permits revocation. Correct the clock rather than lowering the floor.

Market v4 verifies historical v3 commitments using the old serialization. Apply current safety vetoes to the output, including incomplete return economics. Old authorizations do not grandfather a right to act. A new participation experiment binds the current case, arithmetic, managed files, limits and tested language, unit and direction together. The candidate vocabulary is closed and grants no tools. Rolled-back sessions stay pinned and suspended. A changed execution environment cannot serve an old pin. Use the trusted matching checkout for diagnosis. A defective fallback must hold.

## Alternatives and costs

Restoring both files from one backup could resurrect permissions. Local hardware trust, immutable external checkpoints and independently controlled identity are unavailable. Keep the latest protection file separately and refuse inconsistent pairs. Never run old writers on new history. No compaction rule is authorized. Tokens and membership commitments are sensitive metadata. Erasure cannot recall exports or guarantee physical deletion of backups.

The roster uses distinct bearer capabilities in one trusted coordinator domain. A bearer credential does not prove a distinct human. Linux syscall filtering protects fixed arithmetic after trusted imports. It cannot safely run arbitrary candidate plugins. A lost credential or runtime mismatch requires a new reviewed trial. No model promotion, automated monitoring or production deployment follows.
