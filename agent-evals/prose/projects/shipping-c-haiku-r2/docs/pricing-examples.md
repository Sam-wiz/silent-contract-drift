# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, using the rate card in
[RATES.md](RATES.md) (revised 2026-09). Amounts are in cents, and each line shows
the calculation.

Rules applied: weight is rounded up to whole kg, quote = base + per-kg × billed kg,
and parcels over 15 kg add a 500-cent heavy surcharge.

| Zone | Parcel | Calculation | Quote |
|---|---|---|---|
| A | 12 kg | 500 + 80 × 12 | **1460** ($14.60) |
| A | 18 kg | 500 + 80 × 18 + 500 (heavy) | **2440** ($24.40) |
| B | 12 kg | 700 + 110 × 12 | **2020** ($20.20) |
| B | 18 kg | 700 + 110 × 18 + 500 (heavy) | **3180** ($31.80) |
| C | 12 kg | 1100 + 175 × 12 | **3200** ($32.00) |
| C | 18 kg | 1100 + 175 × 18 + 500 (heavy) | **4750** ($47.50) |

The 12 kg parcels are under the heavy threshold, so they pay no surcharge. The 18 kg
parcels are over it, so each pays the 500-cent surcharge.

These figures match what `shipping.quote.quote()` returns for the same inputs.
