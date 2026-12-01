# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, using the current rate card in `shipping/rates.py`. Amounts are in cents, with the dollar figure in brackets.

| Zone | Name     | 12 kg          | 18 kg (heavy)      |
|------|----------|----------------|--------------------|
| A    | Metro    | 1460 ($14.60)  | 2440 ($24.40)      |
| B    | Regional | 2020 ($20.20)  | 3180 ($31.80)      |
| C    | Remote   | 3200 ($32.00)  | 4750 ($47.50)      |

The 12 kg parcel is under the 15 kg heavy threshold, so it takes no surcharge. The 18 kg parcel is over the threshold, so it adds the 500-cent heavy surcharge.
