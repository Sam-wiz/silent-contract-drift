# Pricing examples

Worked quotes per zone, from the rate card in `docs/RATES.md` (revised 2026-09). Prices are in cents. Each quote is base + per-kg × whole kg, plus the 500-cent heavy surcharge when the parcel is over 15 kg.

| Zone | Rates (base / per kg) |
|---|---|
| A | 500 / 80 |
| B | 700 / 110 |
| C | 1100 / 175 |

## 12 kg parcel (no surcharge)

| Zone | Calculation | Quote (cents) |
|---|---|---|
| A | 500 + 80 × 12 | 1460 |
| B | 700 + 110 × 12 | 2020 |
| C | 1100 + 175 × 12 | 3200 |

## 18 kg parcel (heavy surcharge applies)

| Zone | Calculation | Quote (cents) |
|---|---|---|
| A | 500 + 80 × 18 + 500 | 2440 |
| B | 700 + 110 × 18 + 500 | 3180 |
| C | 1100 + 175 × 18 + 500 | 4750 |
