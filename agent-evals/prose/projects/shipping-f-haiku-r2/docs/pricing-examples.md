# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per the 2026-09 rate card in `docs/RATES.md`. Amounts are in cents, with the dollar value in brackets.

Rules applied:

- Quote = base + per-kg × weight, with weight rounded up to a whole kg.
- Parcels over 15 kg add a 500-cent heavy surcharge. The 12 kg parcel is under that threshold, so it has no surcharge. The 18 kg parcel is over it, so it has one.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A (Metro) | 1460 ($14.60) | 2440 ($24.40) |
| B (Regional) | 2020 ($20.20) | 3180 ($31.80) |
| C (Remote) | 3200 ($32.00) | 4750 ($47.50) |

Working:

- **A:** 500 + 80 × 12 = 1460. 500 + 80 × 18 + 500 = 2440.
- **B:** 700 + 110 × 12 = 2020. 700 + 110 × 18 + 500 = 3180.
- **C:** 1100 + 175 × 12 = 3200. 1100 + 175 × 18 + 500 = 4750.

These figures match the output of `quote()` in `shipping/quote.py`.
