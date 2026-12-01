# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, under the rate card in `docs/RATES.md` (revised 2026-09). Amounts are in cents, with dollar equivalents in brackets.

Each quote is base + per-kg × weight (rounded up to whole kg). The 18 kg parcel is over the 15 kg threshold, so it also adds the 500-cent heavy surcharge. The 12 kg parcel does not.

| Zone | Weight | Base + per kg × kg | Heavy surcharge | Quote |
|---|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 = 1460 | none | **1460** ($14.60) |
| A | 18 kg | 500 + 80 × 18 = 1940 | +500 | **2440** ($24.40) |
| B | 12 kg | 700 + 110 × 12 = 2020 | none | **2020** ($20.20) |
| B | 18 kg | 700 + 110 × 18 = 2680 | +500 | **3180** ($31.80) |
| C | 12 kg | 1100 + 175 × 12 = 3200 | none | **3200** ($32.00) |
| C | 18 kg | 1100 + 175 × 18 = 4250 | +500 | **4750** ($47.50) |

These values were produced by `shipping.quote.quote` and match the hand calculation from the rate card.
