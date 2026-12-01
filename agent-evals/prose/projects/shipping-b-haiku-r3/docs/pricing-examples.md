# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, under the current rate card in `docs/RATES.md` (revised 2026-09). Amounts are in cents, with dollars in brackets.

Pricing: base + per-kg × rounded weight, plus a 500-cent heavy surcharge for parcels over 15 kg.

| Zone | Parcel | Calculation | Quote |
|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 ($14.60) |
| A | 18 kg | 500 + 80 × 18 + 500 | 2440 ($24.40) |
| B | 12 kg | 700 + 110 × 12 | 2020 ($20.20) |
| B | 18 kg | 700 + 110 × 18 + 500 | 3180 ($31.80) |
| C | 12 kg | 1100 + 175 × 12 | 3200 ($32.00) |
| C | 18 kg | 1100 + 175 × 18 + 500 | 4750 ($47.50) |

The 12 kg parcels are at or under the 15 kg threshold, so they pay no surcharge. The 18 kg parcels are over it, so they pay 500 cents extra.
