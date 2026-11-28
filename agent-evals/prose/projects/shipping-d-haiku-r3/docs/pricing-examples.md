# Pricing examples

Quotes for a 12 kg and an 18 kg parcel in each zone, per `docs/RATES.md`
(revised 2026-09). All amounts are in cents, with dollars in brackets.

Workings: quote = base + per-kg × rounded weight, plus 500 cents when the
rounded weight is over 15 kg. Both weights are whole kg, so no rounding applies.

| Zone | Weight | Base + per-kg × kg | Heavy surcharge | Quote |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 = 1460 | no (12 ≤ 15) | **1460 (\$14.60)** |
| A | 18 kg | 500 + 80 × 18 = 1940 | yes | **2440 (\$24.40)** |
| B | 12 kg | 700 + 110 × 12 = 2020 | no | **2020 (\$20.20)** |
| B | 18 kg | 700 + 110 × 18 = 2680 | yes | **3180 (\$31.80)** |
| C | 12 kg | 1100 + 175 × 12 = 3200 | no | **3200 (\$32.00)** |
| C | 18 kg | 1100 + 175 × 18 = 4250 | yes | **4750 (\$47.50)** |

The values were produced by `shipping.quote()` and checked by hand against the
rate card.
