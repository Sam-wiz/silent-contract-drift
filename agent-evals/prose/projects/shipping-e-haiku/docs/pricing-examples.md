# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, per the rate card in `docs/RATES.md` (revised 2026-09). All amounts are in cents.

Quote = base + per-kg × rounded weight, plus 500 cents if the rounded weight is over 15 kg.

| Zone | Weight | Base | Per kg × kg | Heavy surcharge | Total |
|---|---|---|---|---|---|
| A | 12 kg | 500 | 80 × 12 = 960 | — | **1460** |
| B | 12 kg | 700 | 110 × 12 = 1320 | — | **2020** |
| C | 12 kg | 1100 | 175 × 12 = 2100 | — | **3200** |
| A | 18 kg | 500 | 80 × 18 = 1440 | 500 | **2440** |
| B | 18 kg | 700 | 110 × 18 = 1980 | 500 | **3180** |
| C | 18 kg | 1100 | 175 × 18 = 3150 | 500 | **4750** |

The 12 kg parcels are at or under the 15 kg threshold, so they carry no surcharge. The 18 kg parcels are over it, so each pays the 500-cent surcharge.

These totals were checked against `shipping.quote()` in the code.
