# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per the rate card in
[RATES.md](RATES.md). Values come from `shipping.quote.quote`; the working is
shown so each figure can be checked by hand.

Rate card: base and per-kg cents are A 500 / 80, B 700 / 110, C 1100 / 175.
Weight is rounded up to whole kg, and parcels over 15 kg add a 500-cent
heavy surcharge.

| Zone | Weight | Working (cents) | Total (cents) | Total |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | 1460 | $14.60 |
| B | 12 kg | 700 + 110 × 12 | 2020 | $20.20 |
| C | 12 kg | 1100 + 175 × 12 | 3200 | $32.00 |
| A | 18 kg | 500 + 80 × 18 + 500 (heavy) | 2440 | $24.40 |
| B | 18 kg | 700 + 110 × 18 + 500 (heavy) | 3180 | $31.80 |
| C | 18 kg | 1100 + 175 × 18 + 500 (heavy) | 4750 | $47.50 |

The 12 kg parcels are under the heavy threshold, so they carry no surcharge.
The 18 kg parcels are over it and each includes the 500-cent surcharge.
