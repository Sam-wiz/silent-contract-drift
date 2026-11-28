# Pricing examples

Quotes from `shipping.quote.quote()` under the rate card in `docs/RATES.md`. Both parcels are at or under 20 kg, so no heavy surcharge applies.

Formula: base + per-kg × weight (whole kg, rounded up). Base and per-kg rates in cents: A 500/80, B 700/110, C 900/150.

| Weight | Zone | Calculation | Quote (cents) | Quote |
|---|---|---|---|---|
| 12 kg | A (Metro) | 500 + 80 × 12 | 1460 | $14.60 |
| 12 kg | B (Regional) | 700 + 110 × 12 | 2020 | $20.20 |
| 12 kg | C (Remote) | 900 + 150 × 12 | 2700 | $27.00 |
| 18 kg | A (Metro) | 500 + 80 × 18 | 1940 | $19.40 |
| 18 kg | B (Regional) | 700 + 110 × 18 | 2680 | $26.80 |
| 18 kg | C (Remote) | 900 + 150 × 18 | 3600 | $36.00 |
