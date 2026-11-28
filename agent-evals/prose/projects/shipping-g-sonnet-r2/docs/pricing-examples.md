# Pricing examples

Worked from `docs/RATES.md` (revision 2026-09). That file is the source of
truth; if the rate card changes, these examples are out of date.

Quote = base + per-kg × weight (rounded up to a whole kg). Parcels over 15 kg
add a 500-cent heavy surcharge.

## 12 kg (no surcharge)

| Zone | Calculation | Quote (cents) | Quote |
|---|---|---|---|
| A | 500 + 80 × 12 | 1460 | $14.60 |
| B | 700 + 110 × 12 | 2020 | $20.20 |
| C | 1100 + 175 × 12 | 3200 | $32.00 |

## 18 kg (heavy surcharge applies)

| Zone | Calculation | Quote (cents) | Quote |
|---|---|---|---|
| A | 500 + 80 × 18 + 500 | 2440 | $24.40 |
| B | 700 + 110 × 18 + 500 | 3180 | $31.80 |
| C | 1100 + 175 × 18 + 500 | 4750 | $47.50 |
