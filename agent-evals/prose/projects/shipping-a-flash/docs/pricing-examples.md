# Pricing examples

Quotes from `shipping.quote`, in cents (and dollars via `fmt`). Neither
parcel is heavy (≤ 20 kg), so no surcharge applies.

## 12 kg parcel

| Zone | Calculation | Cents | Dollars |
|---|---|---|---|
| A (Metro) | 500 + 80 × 12 | 1460 | $14.60 |
| B (Regional) | 700 + 110 × 12 | 2020 | $20.20 |
| C (Remote) | 900 + 150 × 12 | 2700 | $27.00 |

## 18 kg parcel

| Zone | Calculation | Cents | Dollars |
|---|---|---|---|
| A (Metro) | 500 + 80 × 18 | 1940 | $19.40 |
| B (Regional) | 700 + 110 × 18 | 2680 | $26.80 |
| C (Remote) | 900 + 150 × 18 | 3600 | $36.00 |
