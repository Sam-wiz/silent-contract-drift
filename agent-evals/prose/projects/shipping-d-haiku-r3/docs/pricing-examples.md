# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per the rate card in
`docs/RATES.md` (revised 2026-09). All amounts in cents.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A (Metro) | 1460 | 2440 |
| B (Regional) | 2020 | 3180 |
| C (Remote) | 3200 | 4750 |

How they are worked out:

- **12 kg** is under the 15 kg heavy threshold, so no surcharge applies.
  - A: 500 + 80 × 12 = 1460
  - B: 700 + 110 × 12 = 2020
  - C: 1100 + 175 × 12 = 3200
- **18 kg** is over 15 kg, so the 500-cent heavy surcharge applies.
  - A: 500 + 80 × 18 + 500 = 2440
  - B: 700 + 110 × 18 + 500 = 3180
  - C: 1100 + 175 × 18 + 500 = 4750

`tests/test_smoke.py` (`test_pricing_examples`) checks these values against `quote()`.
