# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, computed with `shipping.quote.quote` from the current rate card in `shipping/rates.py` (revised 2026-09). The heavy surcharge applies to parcels over 15 kg after rounding up, so the 18 kg parcel pays it and the 12 kg parcel does not.

| Zone | Name     | 12 kg (no surcharge) | 18 kg (heavy, +$5.00) |
|------|----------|----------------------|-----------------------|
| A    | Metro    | $14.60 (1460 cents)  | $24.40 (2440 cents)   |
| B    | Regional | $20.20 (2020 cents)  | $31.80 (3180 cents)   |
| C    | Remote   | $32.00 (3200 cents)  | $47.50 (4750 cents)   |

How the figures are built, using the card's base and per-kg prices:

- Zone A (base $5.00, $0.80/kg): 12 kg = 500 + 80×12 = 1460. 18 kg = 500 + 80×18 + 500 = 2440.
- Zone B (base $7.00, $1.10/kg): 12 kg = 700 + 110×12 = 2020. 18 kg = 700 + 110×18 + 500 = 3180.
- Zone C (base $11.00, $1.75/kg): 12 kg = 1100 + 175×12 = 3200. 18 kg = 1100 + 175×18 + 500 = 4750.
