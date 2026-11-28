# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, under the current rate card in `shipping/rates.py` (revised 2026-09). Heavy parcels, those over 15 kg, add a 500-cent surcharge.

| Zone | Name | 12 kg | 18 kg (heavy) |
|------|----------|--------------|---------------|
| A | Metro | 1460 ($14.60) | 2440 ($24.40) |
| B | Regional | 2020 ($20.20) | 3180 ($31.80) |
| C | Remote | 3200 ($32.00) | 4750 ($47.50) |

How each figure is built (base + per-kg × kg, plus the surcharge where it applies):

- **Zone A, 12 kg:** 500 + 80 × 12 = 1460
- **Zone A, 18 kg:** 500 + 80 × 18 + 500 = 2440
- **Zone B, 12 kg:** 700 + 110 × 12 = 2020
- **Zone B, 18 kg:** 700 + 110 × 18 + 500 = 3180
- **Zone C, 12 kg:** 1100 + 175 × 12 = 3200
- **Zone C, 18 kg:** 1100 + 175 × 18 + 500 = 4750

These values were produced by calling `quote()` and `is_heavy()` in the project. If `rates.py` changes, this table goes stale and should be regenerated.
