# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per `docs/RATES.md` (revised 2026-09). Prices are in cents, with dollars in brackets.

Quote = base + per-kg × rounded weight, plus 500 cents if the rounded weight is over 15 kg.

## 12 kg parcel (no heavy surcharge)

| Zone | Calculation | Quote |
|---|---|---|
| A (Metro) | 500 + 80 × 12 | 1460 cents ($14.60) |
| B (Regional) | 700 + 110 × 12 | 2020 cents ($20.20) |
| C (Remote) | 1100 + 175 × 12 | 3200 cents ($32.00) |

## 18 kg parcel (heavy surcharge applies)

| Zone | Calculation | Quote |
|---|---|---|
| A (Metro) | 500 + 80 × 18 + 500 | 2440 cents ($24.40) |
| B (Regional) | 700 + 110 × 18 + 500 | 3180 cents ($31.80) |
| C (Remote) | 1100 + 175 × 18 + 500 | 4750 cents ($47.50) |

Both weights are whole kg, so no rounding applies. The figures match the output of `shipping.quote.quote` for each case.
