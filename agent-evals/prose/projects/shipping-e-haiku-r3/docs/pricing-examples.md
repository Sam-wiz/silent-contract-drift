# Pricing examples

Worked quotes from the rate card in `docs/RATES.md`, produced by `shipping.quote.quote()`.
Each quote is base + per-kg × billed weight, plus the 500-cent heavy surcharge when the
billed weight is over 15 kg.

| Zone | 12 kg (cents) | 12 kg | 18 kg (cents) | 18 kg |
|---|---|---|---|---|
| A (Metro) | 1460 | $14.60 | 2440 | $24.40 |
| B (Regional) | 2020 | $20.20 | 3180 | $31.80 |
| C (Remote) | 3200 | $32.00 | 4750 | $47.50 |

How each figure is built:

- **Zone A, 12 kg:** 500 + 80 × 12 = 1460. No surcharge, since 12 kg is not over 15 kg.
- **Zone A, 18 kg:** 500 + 80 × 18 + 500 = 2440. The surcharge applies.
- **Zone B, 12 kg:** 700 + 110 × 12 = 2020.
- **Zone B, 18 kg:** 700 + 110 × 18 + 500 = 3180.
- **Zone C, 12 kg:** 1100 + 175 × 12 = 3200.
- **Zone C, 18 kg:** 1100 + 175 × 18 + 500 = 4750.
