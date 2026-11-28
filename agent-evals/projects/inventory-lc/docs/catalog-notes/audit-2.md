# Catalog audit 2 — full file

Full pass over `data/catalog.csv` (2001 lines: 1 header + 2000 data rows), read end-to-end via the file read tool.

## `qty` distribution (all 2000 data rows)

- count: 2000
- min: -40
- max: 120
- mean: 39.55

473 rows have negative `qty` (sign does not track `kind` — negatives appear on `in`, `hold`, and `release` too), and 12 rows have `qty` exactly 0.

## Sample rows (verbatim)

Early (line 30):

```
MV-00029,LOT-166,SKU-010,COLD,63,2026-10-21,hold,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Middle (line 1185):

```
MV-01184,LOT-199,SKU-043,COLD,115,2026-09-22,in,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Late (line 1888):

```
MV-01887,LOT-117,SKU-044,B2,-35,2026-12-17,out,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

## Notes

- `notes` is the same boilerplate sentence on all 2000 rows — no per-row signal.
- `kind` distribution: in=783, hold=434, release=396, out=387.
