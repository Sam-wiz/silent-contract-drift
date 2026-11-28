# Pricing examples

Quotes from `shipping.quote.quote()` under the rate card in `docs/RATES.md`
(revision 2026-09). Amounts are in cents, with dollar equivalents in brackets.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A (Metro) | 1460 ($14.60) | 2440 ($24.40) |
| B (Regional) | 2020 ($20.20) | 3180 ($31.80) |
| C (Remote) | 3200 ($32.00) | 4750 ($47.50) |

Working, using base + per-kg × rounded weight, plus 500 cents when the parcel is over 15 kg:

- **12 kg** is not heavy (under the 15 kg threshold), so there is no surcharge.
  - A: 500 + 80 × 12 = 1460
  - B: 700 + 110 × 12 = 2020
  - C: 1100 + 175 × 12 = 3200
- **18 kg** is heavy, so each quote adds 500 cents.
  - A: 500 + 80 × 18 + 500 = 2440
  - B: 700 + 110 × 18 + 500 = 3180
  - C: 1100 + 175 × 18 + 500 = 4750

Weights here are whole kilograms, so no rounding applies.
