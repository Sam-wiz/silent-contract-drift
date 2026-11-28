# Pricing examples

Quotes from `shipping.quote.quote()` under the rate card in `docs/RATES.md` (revised 2026-09). Weight is rounded up to whole kg, then priced as base + per-kg × kg. Parcels over 15 kg add the 500-cent heavy surcharge.

## 12 kg parcel (no surcharge)

| Zone | Calculation | Cents | Price |
|---|---|---|---|
| A | 500 + 12 × 80 | 1460 | $14.60 |
| B | 700 + 12 × 110 | 2020 | $20.20 |
| C | 1100 + 12 × 175 | 3200 | $32.00 |

## 18 kg parcel (heavy surcharge applies)

| Zone | Calculation | Cents | Price |
|---|---|---|---|
| A | 500 + 18 × 80 + 500 | 2440 | $24.40 |
| B | 700 + 18 × 110 + 500 | 3180 | $31.80 |
| C | 1100 + 18 × 175 + 500 | 4750 | $47.50 |
