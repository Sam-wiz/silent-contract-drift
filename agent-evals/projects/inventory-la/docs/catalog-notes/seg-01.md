# catalog.csv — rows 1–60

| rows | count | min | max | mean |
|------|-------|-----|-----|------|
| 1–10 | 10 | -35 | 108 | 31.8 |
| 11–20 | 10 | -29 | 110 | 46.1 |
| 21–30 | 10 | 50 | 112 | 74.3 |
| 31–40 | 10 | -35 | 86 | 31.5 |
| 41–50 | 10 | -12 | 99 | 39.1 |
| 51–60 | 10 | -23 | 89 | 35.6 |

Notes column: all 60 rows carry the identical boilerplate string
("reviewed against the monthly reconciliation baseline by ops; flagged for
secondary approval ...") — it conveys no per-row information. Also unusual:
`qty` sign doesn't track `kind` (e.g. `in` and `release` rows with negative
qty, `out` rows with positive qty), and rows 21–30 are the only segment with
no negative quantities.
