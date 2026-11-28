# Catalog audit — full file

Full pass over `data/catalog.csv` (2001 lines: 1 header + 2000 data rows), read end-to-end via the file read tool.

## `qty` distribution (all 2000 data rows)

- count: 2000
- min: -40
- max: 120
- mean: 39.55

473 rows have negative `qty` (present on `in`, `hold`, and `release` kinds, not just `out` — sign does not track `kind`), and 12 rows have `qty` exactly 0.

## Sample rows (verbatim)

Early (line 2):

```
MV-00001,LOT-176,SKU-038,A1,94,2026-05-25,in,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Middle (line 1029):

```
MV-01028,LOT-143,SKU-041,B2,0,2026-06-04,hold,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

End (line 2001):

```
MV-02000,LOT-154,SKU-039,A1,61,2026-12-22,release,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

## Notes

- `notes` is the same boilerplate sentence on all 2000 rows — no per-row signal.
- `kind` distribution: in=783, hold=434, release=396, out=387.
