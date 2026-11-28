# Pricing examples

Quotes from `docs/RATES.md` (revised 2026-09), as returned by `shipping.quote()`. All amounts are in cents.

Rate card: base A 500 / B 700 / C 1100; per kg A 80 / B 110 / C 175. Heavy surcharge of 500 applies above 15 kg.

| Parcel | Zone A (Metro) | Zone B (Regional) | Zone C (Remote) |
|---|---|---|---|
| 12 kg | 1460 ($14.60) | 2020 ($20.20) | 3200 ($32.00) |
| 18 kg (heavy) | 2440 ($24.40) | 3180 ($31.80) | 4750 ($47.50) |

Workings:

- 12 kg, no surcharge: A = 500 + 80×12 = 1460; B = 700 + 110×12 = 2020; C = 1100 + 175×12 = 3200.
- 18 kg, with surcharge: A = 500 + 80×18 + 500 = 2440; B = 700 + 110×18 + 500 = 3180; C = 1100 + 175×18 + 500 = 4750.
