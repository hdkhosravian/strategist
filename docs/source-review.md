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
