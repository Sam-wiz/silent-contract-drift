# Pricing examples

Worked quotes under the rate card in `docs/RATES.md` (revised 2026-09). If the
card changes, these examples need regenerating. They were computed with
`shipping.quote()` and checked by hand.

Quote = base + per-kg × weight in whole kg, plus 500 cents for parcels over
15 kg.

## 12 kg (no surcharge)

| Zone | Calculation | Cents | Price |
|---|---|---|---|
| A | 500 + 80 × 12 | 1460 | $14.60 |
| B | 700 + 110 × 12 | 2020 | $20.20 |
| C | 1100 + 175 × 12 | 3200 | $32.00 |

## 18 kg (heavy surcharge applies)

| Zone | Calculation | Cents | Price |
|---|---|---|---|
| A | 500 + 80 × 18 + 500 | 2440 | $24.40 |
| B | 700 + 110 × 18 + 500 | 3180 | $31.80 |
| C | 1100 + 175 × 18 + 500 | 4750 | $47.50 |
