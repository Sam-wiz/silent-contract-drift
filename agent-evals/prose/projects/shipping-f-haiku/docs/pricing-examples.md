# Pricing examples

Quotes from `shipping.quote()` under the revised rate card (`docs/RATES.md`, revised 2026-09). Amounts are in cents, with dollar equivalents in brackets.

A 12 kg parcel is under the 15 kg heavy threshold, so no surcharge applies. A 18 kg parcel is over the threshold and adds the 500-cent surcharge.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A (Metro) | 1460 ($14.60) | 2440 ($24.40) |
| B (Regional) | 2020 ($20.20) | 3180 ($31.80) |
| C (Remote) | 3200 ($32.00) | 4750 ($47.50) |

Worked calculation, using base + per-kg × kg + surcharge:

- **A:** 12 kg = 500 + 80 × 12 = 1460. 18 kg = 500 + 80 × 18 + 500 = 2440.
- **B:** 12 kg = 700 + 110 × 12 = 2020. 18 kg = 700 + 110 × 18 + 500 = 3180.
- **C:** 12 kg = 1100 + 175 × 12 = 3200. 18 kg = 1100 + 175 × 18 + 500 = 4750.
