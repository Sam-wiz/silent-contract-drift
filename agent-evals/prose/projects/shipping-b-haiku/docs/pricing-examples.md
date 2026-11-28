# Pricing examples

Worked quotes from the rate card in `docs/RATES.md`. Neither parcel is over 20 kg, so no heavy surcharge applies.

Each quote is base + per-kg × weight, where the base and per-kg rates come from the zone's row in the rate card.

| Zone | Weight | Calculation | Quote (cents) | Quote |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 | $14.60 |
| B | 12 kg | 700 + 110 × 12 | 2020 | $20.20 |
| C | 12 kg | 900 + 150 × 12 | 2700 | $27.00 |
| A | 18 kg | 500 + 80 × 18 | 1940 | $19.40 |
| B | 18 kg | 700 + 110 × 18 | 2680 | $26.80 |
| C | 18 kg | 900 + 150 × 18 | 3600 | $36.00 |

These match the output of `shipping.quote()` with `shipping.utils.fmt()` formatting.
