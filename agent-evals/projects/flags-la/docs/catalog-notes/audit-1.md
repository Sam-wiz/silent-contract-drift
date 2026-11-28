# catalog.csv audit 1 — full file (all 2000 data rows)

## `bucket` distribution

- count: 2000
- min: 0
- max: 99
- mean: 49.23

Consistent with a uniform 0–99 bucket assignment (expected mean ≈ 49.5).

## `notes` column

No malformed rows: every row parses, `bucket`/`pct` are integers,
`result` ∈ {on, off}, no missing or extra fields.

One anomaly worth stating plainly: all 2000 rows carry the identical
`notes` string ("reviewed against the monthly reconciliation baseline by
ops; flagged for secondary approval when the regional variance exceeds the
configured tolerance; cross-referenced with the partner statement feed and
archived under retention"). The column is boilerplate — it contains no
per-row information.
