# Catalog audit 1 — full file

`data/catalog.csv`: 1 header + 2000 data rows, read end to end.

## `amount_cents` distribution

- count: 2000
- min: -94644 (STL-00113, USD, reversed)
- max: 94903 (STL-00177, GBP, reversed)
- mean: -257.25

Exactly 1000 negative and 1000 positive amounts — a deliberately balanced
generator, not organic data. Currencies: GBP 532, EUR 503, USD 483, JPY 482.
Statuses: posted 1186, held 442, reversed 372.

## Sample rows (verbatim)

Beginning (line 5):

    STL-00004,2026-05-05,acct-147,1999,USD,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

Middle (line 1005):

    STL-01004,2026-09-06,acct-120,34154,USD,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

End (line 2001, last row):

    STL-02000,2026-09-03,acct-116,73408,GBP,reversed,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

## Notes column

Identical boilerplate on all 2000 rows — carries no per-row information.
