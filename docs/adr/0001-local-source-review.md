# ADR 0001 · Review source coverage before using a number

> **Rollback.** The stricter rule in [ADR 0012](0012-repair.md) applies: do not switch an upgraded journal back to an older launcher; run earlier software only in a separate new home. The controlled demonstration below used a simulated extension interface, so stories S082–S090 remain blocked on an authorized device.

**Status** · Implementation decision for the offline research pilot. The [controlled device demonstration](../phase-2.md) passed. Real-source validation remains open.

## Context

The [plan](../plan/Strategist-Plan.md) assigns source verification to PR 04 and supervised capture to PR 05. The [evidence rules](../../skills/strategy-council/references/evidence.md) require original locators, scope, comparable units, conflicts and time limits. A highlighted passage can omit a qualification. A price can be account-specific. A page missing from a table can reverse a result.

The [reader](../reader.md) gives the owner a one-use local approval and a receipt. The receipt binds the reviewed bytes. It cannot establish the truth of a claim. A pasted export has even less provenance. The design must support both while keeping their origins distinguishable.

## Decision

1. Keep the calculations local and deterministic. Use explicit coverage and terms supplied by the owner. Never request credentials, send data to a provider, infer permission from a pasted document or silently switch reading profiles.
2. Keep the original text, row identifiers, labels, units and digits available for inspection. Interpret only explicitly supported numeric forms. Report missing pages and conflicting terms. Suppress totals when a required page or row is missing.
3. Keep the evidence boundary visible. Label local input as declared. Require the exact accepted capture, matching case, current version, unexpired window and active consent before calling a selection receipt-backed. A local receipt cannot promote a selection to a verified document.
4. Evaluate price terms independently against the requested cohort, quantity, unit and planned purchase time. Preserve checkout failures and reject incomplete cost breakdowns. No averaging of incompatible rates.
5. Keep cancellation and acceptance serialized in the journal. Record only minimal metadata about refused submissions. A late submission must never become a new case note or a model prompt.

## Acceptance and limits

| Story | Required observation | Remaining live evidence |
|---|---|---|
| S086 | An absent footnote prevents a comparable-growth conclusion. Restate both periods when exclusions are supplied. | Inspect the actual report and footnote. |
| S087–S088 | Member terms cannot price a public purchase. A lost coupon, unknown date or expired quote cannot supply an executable amount. | Check eligibility, checkout and charges with authorization. |
| S089 | A four-page Persian example preserves exact cell labels and digits. Missing page three yields 3/4 coverage and no total. | Compare rendered content, headers and pagination on the owner device. |
| S090 | Revocation blocks pending approval, rejects late submissions and distinguishes an earlier acceptance from a pending preview. | Verify actual device cancellation. There is no background dispatch queue yet. |

## Consequences and alternatives

Manual review costs time. It keeps case data local while browser permissions and source quality are being tested. A full browser controller or automatic model extraction would require a separate disclosure and execution design. Persisting raw captures would complicate deletion, backups and scope control. The caller retains protected originals outside Git. Repeat a calculation after evidence changes. No background refresh or remote deletion is implied.

## Rollback

Stop the new operations and disable the unpacked companion. Keep the owner profile and private files intact. Use a launcher compatible with the journal version. Never overwrite an active journal with an older backup to roll back code.
