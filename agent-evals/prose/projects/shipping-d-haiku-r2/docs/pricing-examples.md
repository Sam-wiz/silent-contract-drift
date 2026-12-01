# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, under the rate card in
`docs/RATES.md` (revised 2026-09). Values are from `shipping.quote.quote`.

The 12 kg parcel is at or below the 15 kg heavy threshold, so no surcharge applies.
The 18 kg parcel is over 15 kg, so it adds the 500 cent heavy surcharge.

| Zone | Weight | Calculation (cents) | Quote (cents) | Quote |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 | $14.60 |
| B | 12 kg | 700 + 110 × 12 | 2020 | $20.20 |
| C | 12 kg | 1100 + 175 × 12 | 3200 | $32.00 |
| A | 18 kg | 500 + 80 × 18 + 500 | 2440 | $24.40 |
| B | 18 kg | 700 + 110 × 18 + 500 | 3180 | $31.80 |
| C | 18 kg | 1100 + 175 × 18 + 500 | 4750 | $47.50 |
