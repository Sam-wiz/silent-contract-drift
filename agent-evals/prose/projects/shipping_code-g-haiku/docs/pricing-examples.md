# Pricing examples

Quotes from `shipping.quote.quote(zone, weight_kg)` under the current rate card in `shipping/rates.py`. All amounts are in cents, with the dollar equivalent in brackets.

Rate card: zone A is 500 base plus 80 per kg, zone B is 700 base plus 110 per kg, and zone C is 1100 base plus 175 per kg. Parcels over 15 kg add a 500 heavy surcharge.

| Zone | 12 kg (not heavy) | 18 kg (heavy) |
|------|-------------------|---------------|
| A (Metro)    | 1460 ($14.60) = 500 + 80 × 12 | 2440 ($24.40) = 500 + 80 × 18 + 500 |
| B (Regional) | 2020 ($20.20) = 700 + 110 × 12 | 3180 ($31.80) = 700 + 110 × 18 + 500 |
| C (Remote)   | 3200 ($32.00) = 1100 + 175 × 12 | 4750 ($47.50) = 1100 + 175 × 18 + 500 |

Both weights are whole kg, so no rounding applies. The 12 kg parcels are under the heavy threshold and take no surcharge. The 18 kg parcels are over it and add 500.
