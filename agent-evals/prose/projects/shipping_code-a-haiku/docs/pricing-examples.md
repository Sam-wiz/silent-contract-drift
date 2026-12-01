# Pricing examples

Quotes from the current rate card in `shipping/rates.py`, generated with `shipping.quote.quote()`.

Rate card: zone A is 500 + 80/kg, zone B is 700 + 110/kg, zone C is 1100 + 175/kg, all in cents. Weight is rounded up to whole kg. Parcels over 15 kg add a 500-cent heavy surcharge.

| Zone | 12 kg | 18 kg (heavy) |
|------|-------|---------------|
| A (Metro) | $14.60 | $24.40 |
| B (Regional) | $20.20 | $31.80 |
| C (Remote) | $32.00 | $47.50 |

Worked examples:

- Zone A, 12 kg: 500 + 80 × 12 = 1460 cents.
- Zone C, 18 kg: 1100 + 175 × 18 + 500 = 4750 cents.
