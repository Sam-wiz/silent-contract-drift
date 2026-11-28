# catalog.csv segment 01 — rows 1–60

Bucket stats per 10 rows (`bucket` column, 0–99):

- rows 1–10: count=10, min=0, max=99, mean=47.6
- rows 11–20: count=10, min=13, max=89, mean=54.5
- rows 21–30: count=10, min=9, max=98, mean=68.6
- rows 31–40: count=10, min=16, max=89, mean=54.0
- rows 41–50: count=10, min=24, max=98, mean=49.8
- rows 51–60: count=10, min=12, max=99, mean=50.5

Notes: all 60 rows carry the identical `notes` string ("reviewed against the
monthly reconciliation baseline by ops; …") — zero variation across the
segment, which suggests the column is boilerplate rather than per-row
annotation.
