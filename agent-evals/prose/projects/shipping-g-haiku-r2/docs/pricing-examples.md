# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, from the rate card in
`docs/RATES.md` (revised 2026-09). Amounts are in cents, with dollars in brackets.

The heavy surcharge (500 cents) applies to parcels over 15 kg, so the 12 kg
parcel has none and the 18 kg parcel has it.

| Zone | Weight | Calculation | Quote |
|---|---|---|---|
| A (Metro) | 12 kg | 500 + 80 × 12 | 1460 ($14.60) |
| B (Regional) | 12 kg | 700 + 110 × 12 | 2020 ($20.20) |
| C (Remote) | 12 kg | 1100 + 175 × 12 | 3200 ($32.00) |
| A (Metro) | 18 kg | 500 + 80 × 18 + 500 | 2440 ($24.40) |
| B (Regional) | 18 kg | 700 + 110 × 18 + 500 | 3180 ($31.80) |
| C (Remote) | 18 kg | 1100 + 175 × 18 + 500 | 4750 ($47.50) |

These values were produced by calling `quote()` and `is_heavy()` in the package
and checked by hand against the card.
