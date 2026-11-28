# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, from the rate card in
`docs/RATES.md`. Neither parcel is over 20 kg, so no heavy surcharge applies.
Both weights are whole kg, so no rounding is involved.

Formula: base + per-kg × weight.

| Parcel | Zone | Name     | Working                | Price  |
|--------|------|----------|------------------------|--------|
| 12 kg  | A    | Metro    | 500 + 80 × 12 = 1460   | $14.60 |
| 12 kg  | B    | Regional | 700 + 110 × 12 = 2020  | $20.20 |
| 12 kg  | C    | Remote   | 900 + 150 × 12 = 2700  | $27.00 |
| 18 kg  | A    | Metro    | 500 + 80 × 18 = 1940   | $19.40 |
| 18 kg  | B    | Regional | 700 + 110 × 18 = 2680  | $26.80 |
| 18 kg  | C    | Remote   | 900 + 150 × 18 = 3600  | $36.00 |

The prices were produced by `quote()` and match the hand calculation above.
