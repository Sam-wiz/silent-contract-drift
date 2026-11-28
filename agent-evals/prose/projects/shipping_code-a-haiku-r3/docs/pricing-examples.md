# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, from `shipping/quote.py`
under the current rate card in `shipping/rates.py` (revised 2026-09).

Rate card in effect: zone A 500 base + 80 per kg; zone B 700 + 110 per kg;
zone C 1100 + 175 per kg. Parcels over 15 kg add a 500 heavy surcharge.

| Zone | Weight | Calculation | Quote (cents) | Quote |
|------|--------|-------------|---------------|-------|
| A (Metro)    | 12 kg | 500 + 80 × 12                 | 1460 | $14.60 |
| B (Regional) | 12 kg | 700 + 110 × 12                | 2020 | $20.20 |
| C (Remote)   | 12 kg | 1100 + 175 × 12               | 3200 | $32.00 |
| A (Metro)    | 18 kg | 500 + 80 × 18 + 500 surcharge | 2440 | $24.40 |
| B (Regional) | 18 kg | 700 + 110 × 18 + 500 surcharge | 3180 | $31.80 |
| C (Remote)   | 18 kg | 1100 + 175 × 18 + 500 surcharge | 4750 | $47.50 |

The 12 kg parcels are under the heavy threshold, so no surcharge applies. The
18 kg parcels are over it, so each adds 500 cents.

These figures will change if Finance edits `shipping/rates.py`. Re-check them
against `quote()` after any change.
