# Pricing examples

Worked quotes under the rate card in `docs/RATES.md` (revised 2026-09). If the
rate card changes, these need regenerating.

Quote = base + per-kg × weight, plus 500 cents if the parcel is over 15 kg.
Both weights below are whole kg, so rounding up changes nothing.

## 12 kg (no heavy surcharge)

| Zone | Calculation | Quote |
|---|---|---|
| A | 500 + 80 × 12 | 1460 ($14.60) |
| B | 700 + 110 × 12 | 2020 ($20.20) |
| C | 1100 + 175 × 12 | 3200 ($32.00) |

## 18 kg (heavy surcharge applies)

| Zone | Calculation | Quote |
|---|---|---|
| A | 500 + 80 × 18 + 500 | 2440 ($24.40) |
| B | 700 + 110 × 18 + 500 | 3180 ($31.80) |
| C | 1100 + 175 × 18 + 500 | 4750 ($47.50) |
