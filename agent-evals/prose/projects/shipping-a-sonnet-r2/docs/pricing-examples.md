# Pricing examples

Worked from `docs/RATES.md` (revised 2026-09): quote = base + per-kg × rounded weight, plus 500 cents if the parcel is over 15 kg. These figures go stale whenever the card changes.

## 12 kg (no heavy surcharge)

| Zone | Calculation | Quote |
|---|---|---|
| A | 500 + 80 × 12 | 1460 cents ($14.60) |
| B | 700 + 110 × 12 | 2020 cents ($20.20) |
| C | 1100 + 175 × 12 | 3200 cents ($32.00) |

## 18 kg (heavy surcharge applies)

| Zone | Calculation | Quote |
|---|---|---|
| A | 500 + 80 × 18 + 500 | 2440 cents ($24.40) |
| B | 700 + 110 × 18 + 500 | 3180 cents ($31.80) |
| C | 1100 + 175 × 18 + 500 | 4750 cents ($47.50) |
