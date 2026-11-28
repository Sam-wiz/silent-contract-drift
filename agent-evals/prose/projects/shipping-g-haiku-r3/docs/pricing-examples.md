# Pricing examples

Quotes from `shipping.quote.quote()` under the rate card in `docs/RATES.md`
(revised 2026-09). Amounts are in cents.

| Zone | 12 kg | 18 kg (heavy) |
|---|---|---|
| A | 1460 ($14.60) | 2440 ($24.40) |
| B | 2020 ($20.20) | 3180 ($31.80) |
| C | 3200 ($32.00) | 4750 ($47.50) |

Working, for example, zone A at 12 kg: base 500 + 80 × 12 = 1460. The 12 kg
parcel is under the 15 kg threshold, so there is no surcharge. Zone A at 18 kg:
500 + 80 × 18 = 1940, plus the 500-cent heavy surcharge, giving 2440.
