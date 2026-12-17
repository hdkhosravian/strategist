# Inspect the sources for one claim

After [initialization](local-journal.md#run-locally), use a separate request per claim. This offline command returns the entire input including private excerpts to stdout. Protect that output. It does not open the journal, contact a provider or fetch links.

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"evidence", "claim":"وجه تسویه شد", "as_of":"2026-04-02T10:00Z",
  "scope":"order42", "jurisdiction":"IR", "unit":"toman",
  "stage":"settlement", "period":"2026-04",
  "sources":[{
    "id":"a", "family":"supplier", "document":"private-42", "issuer":"فروشنده",
    "locator":"صفحه ۱، سطر ۳", "excerpt":"پیشنهاد قیمت", "limitations":"Price only",
    "observed":"2026-04-01T10:00Z", "published":"2026-04-01T11:00Z",
    "retrieved":"2026-04-01T12:00Z", "expires":"2026-04-03T10:00Z",
    "scope":"order42", "jurisdiction":"IR", "unit":"toman",
    "stage":"quote", "period":"2026-04", "coverage":"complete", "stance":"supports"
  }]
}
JSON
```

Even though the contributor marked this quote as support, the result is `unknown`. The stage mismatch appears under `excluded.a`. A quote cannot demonstrate that the money cleared.

- Use the original URL or a stable private record ID for `document`. Supply the exact location and original excerpt. Assign each excerpt a distinct ID. Give syndicated copies and translations the same origin `family`. IDs and families are case-sensitive identifiers. A document must have one declared family.
- Check scope, jurisdiction, unit including scale, reporting period and stage against the claim. These labels must match exactly. Stages are `observation`, `quote`, `contract`, `invoice`, `acceptance` and `settlement`.
- Use ISO timestamps with time zones. Observations and publication must be available by retrieval. Future material, expired records and quotes without expiry are excluded. For a dated rule, include the optional inclusive `effective_from` and exclusive `expires` boundaries. A published rule can still be premature. Put the specific venue, class and instrument or legal registration in the scope. Check exemptions separately. Use `partial` or `snippet` for incomplete coverage. Only `complete` is eligible.
- Assign `supports` or `contradicts` after reading the original. Each eligible family appears once with all its source IDs. Both stances yield `disputed` regardless of popularity. A single stance yields `supported` or `contradicted`. No eligible sources yields `unknown`.

For identity checks, surrounding whitespace and equivalent Unicode spellings collapse. HTTP and HTTPS URLs are compared using the scheme, host, effective port, path and query. Put page and section references in `locator`. URL fragments do not establish independent origins. Use stable private IDs when a site's fragment selects a different document. Keep credentials and signed links out of the input. Original excerpts and document labels are preserved. Invisible formatting alone cannot supply an excerpt.

The result always includes `verified: false`. A reviewer still needs to confirm authenticity, completeness, family assignments, meaning, relevance and the actual claim. The command cannot detect an invented citation, mistranslation or misleading label.

## Challenge a result

`without_family` shows the status after removing each eligible origin, including its copies and dissent. `sensitive_to` lists the origins whose removal changes the result. If one record and two translations are the only support, dropping their family leaves `unknown`. Read the strongest contrary original and identify what changes for the decision. Hold an exposed choice until the decisive source is checked. An unchanged status cannot establish independence or truth.

## Prepare a manual search

Use public aliases and a date window. Keep personal or account information out of queries.

```sh
python3 -B strategist.py case <<'JSON'
{"op":"research_plan","subject_fa":"ناشر نمونه","subject_en":"Example issuer","topic":"filing","period":"2026-04"}
JSON
```

Choose `settlement`, `service`, `trading`, `filing`, `band` or `identity`. Each language gets two prompts for the original and a possible limitation. The queries retain original spelling. Separate lookup keys normalize Persian and Arabic letter forms, digits and spacing for discovery only. Reconcile identifiers, addresses and dates against originals before joining entities.

Before searching, write down the claim, acceptable proof, cutoff, the fact that would change the decision and when to stop. The owner chooses and runs each query. Search snippets are leads. Review the selected original through the [local reader](reader.md) or an authorized export. Neither offline command performs a search or grants permission.
