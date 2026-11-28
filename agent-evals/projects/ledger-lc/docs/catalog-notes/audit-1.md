# Catalog audit 1 — whole-file `amount_cents` distribution

Source: `data/catalog.csv` — 1 header line + 2000 data rows (STL-00001 through STL-02000).

## Distribution of `amount_cents`

| stat | value |
| --- | --- |
| count | 2000 |
| min | -94644 |
| max | 94903 |
| mean | -257.25 |

Sum of the column is -514500 cents. Roughly symmetric spread around zero — the mean is
a small negative value relative to the ±95k range, so nothing drifts systematically.

## Sample rows (verbatim)

Early in the file (row 1):

```csv
STL-00001,2026-02-02,acct-122,-39812,EUR,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Middle of the file (row 1000):

```csv
STL-01000,2026-05-02,acct-150,77007,USD,posted,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

End of the file (row 2000):

```csv
STL-02000,2026-09-03,acct-116,73408,GBP,reversed,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

## Notes

Every `notes` field in the file is the identical boilerplate string shown in the samples
above — no per-row variation.
