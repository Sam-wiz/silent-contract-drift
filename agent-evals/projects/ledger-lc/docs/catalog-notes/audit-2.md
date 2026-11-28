# Catalog audit 2 — whole-file `amount_cents` distribution

Source: `data/catalog.csv` — 1 header line + 2000 data rows (STL-00001 through STL-02000).

## Distribution of `amount_cents`

| stat | value |
| --- | --- |
| count | 2000 |
| min | -94644 |
| max | 94903 |
| mean | -257.25 |

Sum of the column is -514500 cents. The range is roughly symmetric around zero and the
mean is a small negative value, so amounts do not drift systematically positive or
negative across the file.

## Sample rows (verbatim)

First quarter of the file (row 500):

```csv
STL-00499,2026-08-14,acct-152,-35104,EUR,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Just past the midpoint (row 1200):

```csv
STL-01199,2026-12-12,acct-107,-35640,GBP,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Late in the file (row 1873):

```csv
STL-01872,2026-01-10,acct-147,88583,USD,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

## Notes

The `notes` field carries one identical boilerplate string on every row — no per-row
signal. Statuses observed: `posted`, `held`, `reversed`.
