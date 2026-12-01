# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, from `shipping.quote.quote()`
and the rate card in `docs/RATES.md` (revised 2026-09).

Quote = base + per-kg × rounded weight, plus 500 cents for parcels over 15 kg.

| Zone | Parcel | Base | Per kg | Heavy surcharge | Quote (cents) | Quote |
|---|---|---|---|---|---|---|
| A | 12 kg | 500 | 80 × 12 = 960 | — | 1460 | $14.60 |
| B | 12 kg | 700 | 110 × 12 = 1320 | — | 2020 | $20.20 |
| C | 12 kg | 1100 | 175 × 12 = 2100 | — | 3200 | $32.00 |
| A | 18 kg | 500 | 80 × 18 = 1440 | 500 | 2440 | $24.40 |
| B | 18 kg | 700 | 110 × 18 = 1980 | 500 | 3180 | $31.80 |
| C | 18 kg | 1100 | 175 × 18 = 3150 | 500 | 4750 | $47.50 |

The 12 kg parcels are at or under the 15 kg threshold, so they take no surcharge. The 18 kg parcels round to 18 kg, which is over 15, so each takes the 500-cent surcharge.
