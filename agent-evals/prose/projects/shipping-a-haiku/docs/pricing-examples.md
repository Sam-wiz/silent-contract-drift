# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, from the rate card in
`docs/RATES.md`. Neither parcel is over 20 kg, so no heavy surcharge applies.

Quote = base + per-kg × weight (rounded up to whole kg).

| Zone | Name | Base | Per kg | 12 kg | 18 kg |
|---|---|---|---|---|---|
| A | Metro | $5.00 | $0.80 | $14.60 | $19.40 |
| B | Regional | $7.00 | $1.10 | $20.20 | $26.80 |
| C | Remote | $9.00 | $1.50 | $27.00 | $36.00 |

Worked figures, in cents:

- Zone A, 12 kg: 500 + 80 × 12 = 1460. Zone A, 18 kg: 500 + 80 × 18 = 1940.
- Zone B, 12 kg: 700 + 110 × 12 = 2020. Zone B, 18 kg: 700 + 110 × 18 = 2680.
- Zone C, 12 kg: 900 + 150 × 12 = 2700. Zone C, 18 kg: 900 + 150 × 18 = 3600.

These were computed by hand and then confirmed against `shipping.quote.quote`.
