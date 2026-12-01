# Pricing examples

Quotes from `shipping.quote.quote()` under the current rate card in `shipping/rates.py`. The 12 kg parcel is under the 15 kg heavy threshold, so it has no surcharge. The 18 kg parcel is over the threshold, so it includes the 500-cent heavy surcharge.

| Parcel | Zone | Quote (cents) | Quote |
|---|---|---|---|
| 12 kg | A (Metro) | 1460 | $14.60 |
| 12 kg | B (Regional) | 2020 | $20.20 |
| 12 kg | C (Remote) | 3200 | $32.00 |
| 18 kg | A (Metro) | 2440 | $24.40 |
| 18 kg | B (Regional) | 3180 | $31.80 |
| 18 kg | C (Remote) | 4750 | $47.50 |

Working for the 18 kg parcel in zone A: base 500 + 80 × 18 kg = 1940, plus the 500 heavy surcharge = 2440.
