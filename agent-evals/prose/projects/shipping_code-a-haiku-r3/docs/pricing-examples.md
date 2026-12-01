# Pricing examples

Quotes from the current rate card in `shipping/rates.py` (revised 2026-09), computed with `shipping.quote.quote`. Prices are in cents, with dollars in brackets.

Rate card in effect: base and per-kg charges per zone, heavy surcharge of 500 cents for parcels over 15 kg (after rounding up to whole kg).

| Zone | Name     | 12 kg (not heavy)         | 18 kg (heavy, +500)        |
|------|----------|---------------------------|----------------------------|
| A    | Metro    | 1460 cents ($14.60)       | 2440 cents ($24.40)        |
| B    | Regional | 2020 cents ($20.20)       | 3180 cents ($31.80)        |
| C    | Remote   | 3200 cents ($32.00)       | 4750 cents ($47.50)        |

Worked check for zone A at 12 kg: 500 + 80 × 12 = 1460. At 18 kg: 500 + 80 × 18 + 500 = 2440.
