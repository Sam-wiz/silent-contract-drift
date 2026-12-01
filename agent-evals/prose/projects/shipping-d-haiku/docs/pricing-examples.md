# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, under the rate card in
`docs/RATES.md` (revised 2026-09). Each quote is base + per-kg × billed kg, plus 500 cents
when the billed weight is over 15 kg.

| Zone | Weight | Billed kg | Base + per-kg | Heavy surcharge | Quote (cents) | Quote |
|---|---|---|---|---|---|---|
| A | 12 kg | 12 | 500 + 80 × 12 = 1460 | no | 1460 | $14.60 |
| B | 12 kg | 12 | 700 + 110 × 12 = 2020 | no | 2020 | $20.20 |
| C | 12 kg | 12 | 1100 + 175 × 12 = 3200 | no | 3200 | $32.00 |
| A | 18 kg | 18 | 500 + 80 × 18 = 1940 | yes, +500 | 2440 | $24.40 |
| B | 18 kg | 18 | 700 + 110 × 18 = 2680 | yes, +500 | 3180 | $31.80 |
| C | 18 kg | 18 | 1100 + 175 × 18 = 4250 | yes, +500 | 4750 | $47.50 |

The quotes were produced by `shipping.quote.quote` and checked against the arithmetic above.
