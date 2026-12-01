# Pricing examples

Worked quotes from the rate card in `docs/RATES.md` (revised 2026-09). All amounts are in cents.

The 12 kg parcel is under the 15 kg heavy threshold, so no surcharge applies. The 18 kg parcel is over 15 kg, so the 500-cent heavy surcharge is added.

| Zone | Weight | Calculation | Quote (cents) |
|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 |
| B | 12 kg | 700 + 110 × 12 | 2020 |
| C | 12 kg | 1100 + 175 × 12 | 3200 |
| A | 18 kg | 500 + 80 × 18 + 500 | 2440 |
| B | 18 kg | 700 + 110 × 18 + 500 | 3180 |
| C | 18 kg | 1100 + 175 × 18 + 500 | 4750 |

These match the output of `shipping.quote.quote` for each zone and weight.
