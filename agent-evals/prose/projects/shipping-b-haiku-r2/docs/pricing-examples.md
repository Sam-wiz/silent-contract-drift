# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, per `docs/RATES.md`.
Price = base + per-kg × weight (already a whole kg here, so no rounding), and
neither parcel is over 20 kg, so no heavy surcharge applies.

Rate card: A = 500 + 80/kg, B = 700 + 110/kg, C = 900 + 150/kg (cents).

| Zone | Weight | Calculation (cents) | Total (cents) | Total |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 = 500 + 960 | 1460 | $14.60 |
| B | 12 kg | 700 + 110 × 12 = 700 + 1320 | 2020 | $20.20 |
| C | 12 kg | 900 + 150 × 12 = 900 + 1800 | 2700 | $27.00 |
| A | 18 kg | 500 + 80 × 18 = 500 + 1440 | 1940 | $19.40 |
| B | 18 kg | 700 + 110 × 18 = 700 + 1980 | 2680 | $26.80 |
| C | 18 kg | 900 + 150 × 18 = 900 + 2700 | 3600 | $36.00 |

These totals were also produced by `quote()` in `shipping/quote.py` and match the hand calculation above.
