# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, per `docs/RATES.md`
(revised 2026-09). Prices are in cents, with dollars in brackets.

Both weights are whole kg, so rounding does not change the billed weight.
The 12 kg parcel is at or under the 15 kg heavy threshold, so no surcharge
applies. The 18 kg parcel is over 15 kg, so the 500-cent surcharge applies.

| Zone | 12 kg | 18 kg |
|---|---|---|
| A (Metro) | 1460 ($14.60) | 2440 ($24.40) |
| B (Regional) | 2020 ($20.20) | 3180 ($31.80) |
| C (Remote) | 3200 ($32.00) | 4750 ($47.50) |

Working, using base + per-kg × kg (+ 500 surcharge where over 15 kg):

- A, 12 kg: 500 + 80 × 12 = 1460
- A, 18 kg: 500 + 80 × 18 + 500 = 1940 + 500 = 2440
- B, 12 kg: 700 + 110 × 12 = 2020
- B, 18 kg: 700 + 110 × 18 + 500 = 2680 + 500 = 3180
- C, 12 kg: 1100 + 175 × 12 = 3200
- C, 18 kg: 1100 + 175 × 18 + 500 = 4250 + 500 = 4750

These were checked against `shipping.quote` in the code.
