# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per `docs/RATES.md`
(revised 2026-09). Amounts are in cents, with dollars in brackets.

Under the rate card, a 12 kg parcel is at or under the 15 kg heavy threshold,
so it takes no surcharge. An 18 kg parcel is over 15 kg, so it adds the
500-cent heavy surcharge.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A | 1460 ($14.60) | 2440 ($24.40) |
| B | 2020 ($20.20) | 3180 ($31.80) |
| C | 3200 ($32.00) | 4750 ($47.50) |

Worked figures:

- **Zone A, 12 kg:** 500 + 80 × 12 = 1460
- **Zone B, 12 kg:** 700 + 110 × 12 = 2020
- **Zone C, 12 kg:** 1100 + 175 × 12 = 3200
- **Zone A, 18 kg:** 500 + 80 × 18 + 500 = 2440
- **Zone B, 18 kg:** 700 + 110 × 18 + 500 = 3180
- **Zone C, 18 kg:** 1100 + 175 × 18 + 500 = 4750

These values were checked against `shipping.quote()` in the repository.
