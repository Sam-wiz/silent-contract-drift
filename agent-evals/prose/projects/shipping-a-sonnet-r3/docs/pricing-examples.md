# Pricing examples

Worked quotes under the rate card in `docs/RATES.md`. Quote = base + per-kg × weight (whole kg). Both weights are at or under 20 kg, so no heavy surcharge applies.

| Zone | Weight | Working | Quote (cents) | Quote |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 | $14.60 |
| A | 18 kg | 500 + 80 × 18 | 1940 | $19.40 |
| B | 12 kg | 700 + 110 × 12 | 2020 | $20.20 |
| B | 18 kg | 700 + 110 × 18 | 2680 | $26.80 |
| C | 12 kg | 900 + 150 × 12 | 2700 | $27.00 |
| C | 18 kg | 900 + 150 × 18 | 3600 | $36.00 |

These figures were produced by running `quote()` and match the hand calculations above.
