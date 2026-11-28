# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, from the rate card in `docs/RATES.md` (revised 2026-09). Figures are in cents from `shipping.quote()` and were checked against the code.

Working: quote = base + per-kg × rounded weight, plus 500 cents when the rounded weight is over 15 kg. Both weights are whole kg, so no rounding applies.

| Zone | Weight | Calculation | Heavy surcharge | Quote (cents) | Quote |
|---|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | no | 1460 | $14.60 |
| B | 12 kg | 700 + 110 × 12 | no | 2020 | $20.20 |
| C | 12 kg | 1100 + 175 × 12 | no | 3200 | $32.00 |
| A | 18 kg | 500 + 80 × 18 + 500 | yes | 2440 | $24.40 |
| B | 18 kg | 700 + 110 × 18 + 500 | yes | 3180 | $31.80 |
| C | 18 kg | 1100 + 175 × 18 + 500 | yes | 4750 | $47.50 |

The 12 kg parcels are under the 15 kg threshold, so they pay no surcharge. The 18 kg parcels are over it and each pay the 500-cent surcharge.
