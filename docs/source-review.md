# Check transcribed research locally

These checks implement [ADR 0001](adr/0001-local-source-review.md). Use one UTF-8 JSON object per [case command](local-journal.md#run-locally). No command here visits a URL or sends evidence to a provider. The calculations depend on the supplied data. Keep inputs and outputs private.

## Continuing operations · S086

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"report_growth", "document":"filing-1", "scope":"consolidated",
  "unit":"million rial", "coverage":"table_and_notes", "comparable":true,
  "prior":{"period":"2024","locator":"row 7 col B","reported":100,"excluded":0},
  "current":{"period":"2025","locator":"row 7 col C","reported":120,"excluded":30},
  "footnote":{"locator":"note 4","excerpt":"Exclude the sold division."}
}
JSON
```

Reported revenue rose from 100 to 120. Removing the sold division leaves 90 against 100, a 10% decline on the declared basis. Use signed whole amounts in the same unit and scale. The exclusion is the contribution included in the reported amount. Use zero only after checking that no adjustment is required.

Set coverage to `snippet`, `table_only` or `table_and_notes`. Use `null` for an unavailable footnote or number. If either period lacks evidence or the scopes are incomparable, the result lists gaps and withholds growth. A nonpositive prior base prevents a percentage calculation. The check cannot interpret a footnote, authenticate a filing or verify the entire document.

## Applicable price · S087–S088

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"quote_review","scope":"order","quantity":10,"unit":"rial","cohort":"public",
  "as_of":"2026-04-01T12:00Z","purchase_at":"2026-04-03T10:00Z",
  "offers":[{
    "id":"vendor","kind":"signed_quote","scope":"order","quantity":10,"unit":"rial",
    "cohort":"public","observed":"2026-04-01T10:00Z","valid_from":"2026-04-01T10:00Z",
    "expires":"2026-04-04T10:00Z","terms":"confirmed",
    "unit_price":80,"tax":10,"delivery":20,"fees":5
  }]
}
JSON
```

Ten units at 80 plus the three order-level charges cost 835. Use an alias for the original source and a scope ID for the exact order. Keep the private mapping locally. Supply the intended cohort (`member` or `public`) separately for each comparison. Never include a customer name, account number or coupon code.

Only confirmed checkout terms or signed quotes can qualify. Classify other sources as `listing` or `screenshot`. Set `terms` to `withdrawn` if a coupon disappears or `unknown` when unconfirmed. Enter zero for confirmed no charge and `null` for missing costs or dates. The start is inclusive and expiry exclusive. Use original dates with time zones. Compare quantity, scope, cohort and units exactly.

If no offer qualifies, request fresh terms. Expired but otherwise matching prices remain separate reference points for sensitivity analysis. No result confirms that checkout will succeed, reserves a price or demonstrates settlement.

### Compare selections with local receipts

Use `reader` with `action` set to `quotes` and one previously accepted selection per offer. Replace each placeholder with the original capture object including browser IDs and an offer object in the format above. Use distinct offer aliases. Keep both objects private.

```json
{
  "op":"reader","action":"quotes","case_id":"CASE_ID",
  "scope":"order","quantity":10,"unit":"rial","purchase_at":"2030-04-03T10:00Z",
  "selections":[
    {"reader_id":"PUBLIC_ID","capture":"ORIGINAL_PUBLIC_CAPTURE","offer":"PUBLIC_OFFER"},
    {"reader_id":"MEMBER_ID","capture":"ORIGINAL_MEMBER_CAPTURE","offer":"MEMBER_OFFER"}
  ]
}
```

The journal uses its own clock for the decision time. An observation after capture or an access label differing from the offer cohort fails the request. Each original must still match its unexpired, unrevoked acceptance in this case version. Read `cohorts.public` and `cohorts.member` independently. An absent cohort needs fresh terms. The receipt binds the capture only. Check the transcribed costs and dates against the original and declare any checkout withdrawal before relying on a number. The result remains unverified.

## Paginated Persian tables · S089

Use a separate [reader approval](reader.md) for each highlighted page in a dynamic table. Keep the same case version, URL, browser tab, document, issuer, title and access context. Each selection must contain all header lines followed by tab-separated data rows. Do not select subtotal rows, repeated totals or a footer. The last header line determines the column count. Use a stable row key across all pages.

Send the following shape to the local case command. Replace the placeholder capture with the **original capture object from the popup**, including its local tab and document identifiers. A receipt alone cannot reconstruct private content. Supply one object per available page.

```json
{
  "op":"reader","action":"table","case_id":"CASE_ID",
  "page_count":4,"row_count":4,"headers":["فروش","ردیف\tمبلغ (ریال)"],
  "key_column":0,"value_column":1,
  "pages":[{"number":1,"reader_id":"READER_ID","capture":"ORIGINAL_CAPTURE_OBJECT"}]
}
```

Page numbers start at one. Column indexes start at zero. Counts, page labels, the selected measure and the decision to add it are owner declarations. Compare them with the rendered source. The tool preserves the original cell, row key and locator and accepts whole values written with Latin, Persian or Arabic digits. It rejects mixed grouping separators, decimal values, duplicate rows and inconsistent headers. The missing-page list is bounded to 10,000 pages.

Every supplied capture must still match its accepted digest and the original permission window. If page three is missing, pages one, two and four yield `3/4`, `missing_pages: [3]` and a null total. A row-count mismatch also suppresses the total. If the site changes the document, omits headers, flattens cells or takes longer than the permission window, request a permitted export. No calculation proves the site was read or the declared page count is accurate.
