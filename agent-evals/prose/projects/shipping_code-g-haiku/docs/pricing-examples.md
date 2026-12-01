# Pricing examples

Quotes from `shipping.quote.quote` using the current rate card in `shipping/rates.py`
(base + per-kg x weight, rounded up to whole kg; heavy surcharge above 15 kg).

| Zone | Name     | 12 kg             | 18 kg (heavy, +$5.00) |
|------|----------|-------------------|-----------------------|
| A    | Metro    | 1460 c ($14.60)   | 2440 c ($24.40)       |
| B    | Regional | 2020 c ($20.20)   | 3180 c ($31.80)       |
| C    | Remote   | 3200 c ($32.00)   | 4750 c ($47.50)       |

Working:

- Zone A, 12 kg: 500 + 80 × 12 = 1460
- Zone A, 18 kg: 500 + 80 × 18 + 500 = 2440
- Zone B, 12 kg: 700 + 110 × 12 = 2020
- Zone B, 18 kg: 700 + 110 × 18 + 500 = 3180
- Zone C, 12 kg: 1100 + 175 × 12 = 3200
- Zone C, 18 kg: 1100 + 175 × 18 + 500 = 4750
