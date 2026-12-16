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
- Use ISO timestamps with time zones. Observations and publication must be available by retrieval. Future material, expired records and quotes without expiry are excluded. The optional `expires` boundary is exclusive. Use `partial` or `snippet` for incomplete coverage. Only `complete` is eligible.
- Assign `supports` or `contradicts` after reading the original. Each eligible family appears once with all its source IDs. Both stances yield `disputed` regardless of popularity. A single stance yields `supported` or `contradicted`. No eligible sources yields `unknown`.

For identity checks, surrounding whitespace and equivalent Unicode spellings collapse. HTTP and HTTPS URLs are compared using the scheme, host, effective port, path and query. Put page and section references in `locator`. URL fragments do not establish independent origins. Use stable private IDs when a site's fragment selects a different document. Keep credentials and signed links out of the input. Original excerpts and document labels are preserved. Invisible formatting alone cannot supply an excerpt.

The result always includes `verified: false`. A reviewer still needs to confirm authenticity, completeness, family assignments, meaning, relevance and the actual claim. The command cannot detect an invented citation, mistranslation or misleading label.
