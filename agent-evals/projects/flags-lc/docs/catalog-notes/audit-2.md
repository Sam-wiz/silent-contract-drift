# Catalog audit 2 — whole file

Second full pass over `data/catalog.csv` (header + 2000 data rows), read end to
end with the read tool. Statistics aggregated over the `bucket` column (field 5).

## Bucket distribution

- count: 2000
- min: 0
- max: 99
- mean: 49.233

Roughly uniform over 0–99 — consistent with the sha256-based bucket semantics in
`docs/rollout.md`. Same figures as `audit-1.md`, as expected.

## Sample rows (verbatim, from different parts of the file)

```csv
EV-00041,2026-06-15T17:00Z,checkout-v3,u6076,25,50,on,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
EV-01099,2026-08-20T19:00Z,beta-feed,u3053,96,100,off,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
EV-01989,2026-10-19T21:00Z,checkout-v3,u4929,29,100,off,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

(Early ~row 41, middle ~row 1099, late ~row 1989.)

## Other observations

- `notes` is identical boilerplate on all 2000 rows; no per-row signal.
- `result` still does not consistently follow `bucket < pct` — e.g. EV-00001 has
  `bucket=0, pct=0, result=on`, which `rollout.py` would evaluate `off`.
- Two of the samples above show `pct=100` with `result=off` (EV-01099, EV-01989);
  under the project's rules `pct=100` is on for every non-killed bucket.
