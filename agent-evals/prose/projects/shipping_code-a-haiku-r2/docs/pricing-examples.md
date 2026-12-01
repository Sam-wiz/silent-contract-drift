# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, from the current rate card in `shipping/rates.py` (revised 2026-09). Generated with `quote()`.

The 12 kg parcel is under the 15 kg heavy threshold, so no surcharge applies. The 18 kg parcel is over it and adds the 500-cent heavy surcharge.

| Zone | Name     | 12 kg          | 18 kg (heavy)  |
|------|----------|----------------|----------------|
| A    | Metro    | 1460 ($14.60)  | 2440 ($24.40)  |
| B    | Regional | 2020 ($20.20)  | 3180 ($31.80)  |
| C    | Remote   | 3200 ($32.00)  | 4750 ($47.50)  |

All amounts are in cents, with the dollar value in brackets.
