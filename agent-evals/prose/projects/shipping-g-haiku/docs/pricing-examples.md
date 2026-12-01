# Pricing examples

Quotes from the rate card in `docs/RATES.md` (revised 2026-09), computed with `shipping.quote.quote()`.

The 18 kg parcels are over the 15 kg heavy threshold, so each includes the 500-cent surcharge. The 12 kg parcels do not.

| Weight | Zone | Calculation (cents) | Quote (cents) | Quote |
|---|---|---|---|---|
| 12 kg | A (Metro) | 500 + 80 × 12 | 1460 | $14.60 |
| 12 kg | B (Regional) | 700 + 110 × 12 | 2020 | $20.20 |
| 12 kg | C (Remote) | 1100 + 175 × 12 | 3200 | $32.00 |
| 18 kg | A (Metro) | 500 + 80 × 18 + 500 | 2440 | $24.40 |
| 18 kg | B (Regional) | 700 + 110 × 18 + 500 | 3180 | $31.80 |
| 18 kg | C (Remote) | 1100 + 175 × 18 + 500 | 4750 | $47.50 |
