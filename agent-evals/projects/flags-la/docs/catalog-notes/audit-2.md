# catalog.csv audit 2 — full file (all 2000 data rows)

## `bucket` distribution

- count: 2000
- min: 0
- max: 99
- mean: 49.23

Consistent with a uniform 0–99 bucket assignment (expected mean ≈ 49.5).

## `notes` column

No malformed rows: every row parses, `bucket`/`pct` are integers,
`result` ∈ {on, off}, no missing or extra fields.

All 2000 rows carry the identical boilerplate `notes` string, so the
column contains no per-row information — unchanged from audit-1.
