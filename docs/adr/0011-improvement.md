# 0011 Local improvement and review receipts

> **Superseded in part.** [ADR 0012](0012-repair.md) overrides conflicting operational details below. Where rollback or retry advice differs, follow ADR 0012: never auto-retry a dispatched digest, never downgrade data files and run earlier software only in a separate new home.

PR 10 shares the single-owner journal lock and the PR 08 review need. Create schema 18 only on first explicit enrollment. One case version owns each bounded JSON record. Any case advance deletes the experiments and grants. Every change also records a fence in the existing protection transaction. On replay discard the older affected record and deny reuse of its identifier, even when the restored journal predates registration. This deliberately sacrifices availability. Keep the latest revocations.sqlite3. Joint rollback remains undetectable. Never use an older writer after upgrade.

Manual owner invocation is the only clock tick. Commit one local receipt per deadline or substantive origin revision. A crash after commit can lose stdout. Read status and acknowledge the stored receipt. No automatic retry or proof of external delivery. An offline feed fixture supplies structured facts, never text or network instructions. Identity and publication times must be curated before admission. Translations must use the same origin. A local owner can mislabel these and can edit both databases.

Roll back by cancelling authorizations, withdrawing experiments and leaving the upgraded journal closed. Use a separate new home for earlier software. Do not downgrade data files.
