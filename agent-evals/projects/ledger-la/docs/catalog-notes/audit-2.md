# Catalog audit 2 — full file

`data/catalog.csv`: 1 header + 2000 data rows, read end to end via the read tool
(all 2001 lines covered across contiguous chunks).

## `amount_cents` distribution

- count: 2000
- min: -94644 (STL-00113)
- max: 94903 (STL-00177)
- mean: -257.25

Split: 1000 negative / 1000 positive, zero zeroes — a balanced synthetic
generator. Currencies: GBP 532, EUR 503, USD 483, JPY 482. Statuses:
posted 1186, held 442, reversed 372.

## Sample rows (verbatim)

Early (line 282):

    STL-00281,2026-06-12,acct-124,-84770,USD,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

Middle (line 1042):

    STL-01041,2026-10-16,acct-109,67912,EUR,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

Late (line 1981):

    STL-01980,2026-01-10,acct-143,960,JPY,held,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention

## Notes column

Identical boilerplate on all 2000 rows — no per-row signal.
