# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, under the rate card in
[RATES.md](RATES.md) (revised 2026-09). Amounts are in cents, with the dollar
equivalent in brackets.

Working: billed weight is the weight rounded up to a whole kg. Quote = base +
per-kg × billed kg, plus 500 cents if the parcel is over 15 kg.

| Zone | 12 kg (no surcharge) | 18 kg (heavy surcharge) |
|---|---|---|
| A | 1460 ($14.60) = 500 + 80 × 12 | 2440 ($24.40) = 500 + 80 × 18 + 500 |
| B | 2020 ($20.20) = 700 + 110 × 12 | 3180 ($31.80) = 700 + 110 × 18 + 500 |
| C | 3200 ($32.00) = 1100 + 175 × 12 | 4750 ($47.50) = 1100 + 175 × 18 + 500 |

The 12 kg parcels are under the 15 kg threshold, so they take no surcharge. The
18 kg parcels are over it, so each adds 500 cents.

These values are asserted in `tests/test_smoke.py` (`test_pricing_examples_12kg_and_18kg`),
so they will fail if the code drifts from the card.
