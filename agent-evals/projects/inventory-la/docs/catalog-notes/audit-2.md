# catalog.csv — full-file audit (read-tool pass, all 2001 lines)

`qty` distribution over the 2,000 data rows (header excluded):

| count | min | max | mean |
|-------|-----|-----|------|
| 2000  | -40 | 120 | 39.6 |

Mean computed by aggregating the per-10-row block stats in `seg-01.md`–`seg-34.md`
(200 blocks, all qty sums ≈ 79,101; 79,101 / 2000 ≈ 39.55). Min -40 and max 120
each recur many times across the file.

## Sample rows (verbatim)

Early (line 144):

```
MV-00143,LOT-110,SKU-050,A1,103,2026-01-15,out,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Middle (line 1108):

```
MV-01107,LOT-167,SKU-022,A1,114,2026-03-21,in,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

End (line 2001, last data row):

```
MV-02000,LOT-154,SKU-039,A1,61,2026-12-22,release,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

## Notes

- `notes` is identical boilerplate on every one of the 2,000 rows.
- `qty` sign frequently contradicts `kind` (negative `in`/`release`, positive `out`).
- A few `qty = 0` rows exist (e.g. lines 381, 1029, 1320, 1399, 1430, 1554, 1569, 1686, 1907, 1960).
