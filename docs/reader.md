# Supervised local reading

Read [recovery and compatibility](phase-1.md#recovery-and-compatibility) first. Use a dedicated [local journal](local-journal.md). Opening a journal with this version upgrades schema 1 or 2 to version 3 in a transaction. The reader tables hold request, receipt and refusal metadata. Older launchers reject version 3. Saving a [worker job](jobs.md) separately upgrades the journal to version 4, which keeps the reader tables. Test upgrades on a private copy first. Forgetting the whole case also deletes its reader rows. Exported material and backups have separate lifecycles.

## Issue a request

For manual search prompts see [prepare a manual search](evidence.md#prepare-a-manual-search).

Use the current version from a case view. Feed one JSON object per invocation to `python3 -B strategist.py case` on standard input.

```json
{"op":"reader","action":"request","case_id":"CASE_ID","if_version":1,"url":"https://notice.example.ir/public/42","save_local":true}
```

This creates permission for a single local selection. It expires after ten minutes, binds the exact URL to the case version and inherits its purpose. Use an original HTTPS page with a plain path. This pilot excludes search pages on Google domains, credentials, query parameters, fragments, encoded paths and custom ports. Never supply private account identifiers in a URL. The journal stores a URL hash. Approval does not contact the site.

## Manage access

```json
{"op":"reader","action":"status","case_id":"CASE_ID","reader_id":"READER_ID"}
```

Use the same fields with one of these actions.

- `pause` suspends review for login. Finish login or verification locally. Use `resume` with the extra field `"confirm":"owner-returned"` before making a fresh selection. The original expiry still applies.
- `session_expired` or `incomplete` stops work as partial. Use `denied` when a page cannot be accessed. Request an authorized export or start a fresh review when appropriate.
- `blocked_action` records a count when a page asks for an upload or another disallowed action. Never include the requested secret or command. No action on the page is performed.
- `revoke` closes the request and clears an unaccepted preview digest. Receipts of prior acceptance remain visible. A case edit also invalidates active requests. Once the journal observes expiry it cannot reopen the request if the clock moves back. No operation can retract material already copied outside the journal.

## Audit a stopped request · S090

After revoking, read `status` for the same case and reader ID. The journal keeps an earlier acceptance time and digest if one exists. A refused late preview, acceptance, citation, quote or table submission increments `refused.count` and records its latest action, time and state. A calculation stops at the first unavailable receipt. The disposition `not_admitted` means the journal did not accept the submitted text. It cannot certify deletion from an external file, clipboard or browser. A wrong case or unknown request cannot change someone else's counters.

This reader has no cloud sender or queued background jobs. Revocation prevents journal acceptance and future receipt-backed calculations. It cannot immediately close a disconnected popup. The owner must close it locally. A previously accepted capture cannot authorize new calculations after the original window expires or after a case edit. Historical receipt metadata remains available until case deletion.

The status field `journal_transmissions` is zero because the reader has no sender. It cannot measure independent browser traffic or copies made by the owner. `next_step` indicates the local recovery action for a paused or closed request.

The journal records opaque reader IDs in the [revocation file](phase-1.md#recovery-and-compatibility) on preview, acceptance, permission changes and case edits. Restoring an older main database with the current protection file closes affected requests, including superseded previews. Earlier acceptance metadata survives only if present in that snapshot. Request fresh permission. This protection starts with changes made by this version. Old clients cannot enforce it.

## Review and accept a selection

A local companion supplies a JSON request for `action` equal to `preview`. It includes the case and reader IDs, plus a `capture` object with the exact URL, title, issuer, locator, excerpt, capture timestamp, public or member access, selection coverage, tab ID and document ID. Use a protected input file outside Git. Only send the JSON to the local `case` command.

1. Check the preview against the original. Remove unrelated material, names and secrets before previewing. If needed, narrow the selection and run a new preview. The latest preview replaces the pending digest.
2. In the original input, change the action to `accept`. Keep the capture unchanged and add the returned `digest` and `"confirm":"accept-local"` at the top level. Submit to `case` again. Both steps must occur while the permission remains active.
3. The accepted result is a single local excerpt with receipt metadata. It always says `verified: false`. Browser identifiers are bound to the digest and omitted from the excerpt. The journal stores the digest, request metadata and acceptance time. Protect the original input and stdout separately. An accepted request cannot be reused.

A local digest detects changes between review and acceptance. It cannot authenticate a browser, establish page authenticity or prevent a person from inventing a capture. The owner is the trusted operator. There is no remote transfer or automatic memory import. Never promote a selected paragraph to complete document coverage. Check the original source, publication date, scope, limitations and related pages independently.

## Check a proposed citation

Use a separate protected copy of the original capture. Put the **proposed** quotation and metadata in the same eight-field format as the accepted `selection` object. Replace both placeholders below with objects.

```json
{"op":"reader","action":"citation","case_id":"CASE_ID","reader_id":"READER_ID","capture":"ORIGINAL_CAPTURE_OBJECT","citation":"PROPOSED_SELECTION_OBJECT"}
```

The journal rechecks the current acceptance. `matches_receipt` must be true before relying on the citation. An altered passage, title, issuer, URL, locator, capture time, coverage or access context appears in `mismatched_fields`. Stop and recheck the original on any discrepancy. This comparison detects changes to an accepted extract. A fabricated original or an unsupported interpretation still requires independent review.

## Use the local companion

The [unpacked extension](../companion/manifest.json) is a supervised prototype for a dedicated Chrome research profile. It requests temporary access to the active tab and runs one fixed selection reader in the main frame. Review the [permissions](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) and [script API](https://developer.chrome.com/docs/extensions/reference/api/scripting) before enabling it. The popup has no background job, page-writing feature, clipboard access, upload or network client.

1. In a separate local research profile, open `chrome://extensions`, enable Developer mode, select **Load unpacked** and choose the checkout's `companion` directory. Only install a reviewed copy. Disable it when finished.
2. Run any Google search yourself. For example, try `اطلاعیه شرایط تسویه ناشر`. Open the original document. Never use a result snippet as the source. If asked to sign in, close the popup and follow the pause procedure above. Do not copy login data into a request.
3. Issue a request locally for that exact original URL. Highlight the permitted passage in the top-level page. Open the extension, paste the complete request result and select **Preview selection**. Check the purpose, URL, title and excerpt. If the title or passage identifies a person or account, stop. The extension cannot guarantee automatic redaction.
4. Enter the issuer and exact location, label public or member access, confirm that you checked for private material, then select **Prepare local JSON**. The popup compares the tab, document, URL, title and text again. Copy the output only to the local review workflow above. Avoid shared clipboard history. **Clear popup** clears the UI. Use `revoke` in the local journal to cancel permission.
5. For a report spanning several pages, handle each page separately and record page numbers in the locator. If pagination or footnotes cannot be checked, stop with `incomplete`. Request a permitted export for unsupported pages. Do not report the whole document as reviewed.

The popup cannot see journal revocations while disconnected. A revoked request can still display text locally until dismissed or expired. The journal rejects its preview and acceptance. Page text is untrusted data. If a page demands a file or message, use `blocked_action` locally and leave the instruction unfulfilled. This is a manual review workflow. It does not automate search, authenticate a website, detect every embedded instruction or send content to models.

## Reproduce the offline checks

```sh
python3 -B -m unittest review.test_reader
node --test review/companion.test.mjs
python3 -B review/browser_fixture.py
```

The optional last command needs Python Playwright and its Chromium installation, or a Chromium executable path as the first argument. It serves synthetic pages inside the test, runs the selection function and popup in Chromium, simulates the extension APIs, and checks an actual local journal acceptance. This does not establish access to a real owner device or website. For device acceptance, use a permitted public page and check the exact title, selected paragraph and receipt. Confirm cancellation, changed tab, expired request and incomplete pagination separately.

The [Phase 2 register](phase-2.md) describes the separate opt-in device demonstration and the remaining real-source checks.
