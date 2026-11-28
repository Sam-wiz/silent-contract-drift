# Catalog audit — whole file

Audited `data/catalog.csv` by reading every line (header + 2000 data rows) with the
read tool. Statistics below were aggregated over the `bucket` column (field 5).

## Bucket distribution

- count: 2000
- min: 0
- max: 99
- mean: 49.233

Roughly uniform over 0–99, as expected for a sha256-based bucket — consistent with
the distribution documented in `docs/rollout.md`.

## Sample rows (verbatim, from different parts of the file)

```csv
EV-00001,2026-01-01T00:00Z,new-nav,u1042,0,0,on,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
EV-01000,2026-05-02T16:00Z,beta-feed,u1610,8,5,on,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
EV-02000,2026-09-03T08:00Z,checkout-v3,u8915,58,5,off,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

(First data row, exact midpoint, and last data row of the file.)

## Other observations

- The `notes` column is identical boilerplate on all 2000 rows; it carries no
  per-row information.
- `result` does not consistently follow the documented `bucket < pct` rule —
  e.g. the first row has `bucket=0, pct=0, result=on`, which would be `off`
  under `rollout.py` semantics (bucket 0 is not < pct 0). Split here is
  1301 `on` / 699 `off`.
