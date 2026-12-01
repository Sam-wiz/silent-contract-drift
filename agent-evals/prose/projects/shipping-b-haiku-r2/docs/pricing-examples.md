# Pricing examples

Worked quotes from the rate card in `docs/RATES.md`. All amounts are in cents, with dollars in brackets. Neither parcel is over 20 kg, so no heavy surcharge applies.

Formula: base + per-kg × billed kg, where billed kg is the weight rounded up.

## 12 kg parcel

| Zone | Calculation | Quote |
|---|---|---|
| A (Metro) | 500 + 80 × 12 = 500 + 960 | 1460 ($14.60) |
| B (Regional) | 700 + 110 × 12 = 700 + 1320 | 2020 ($20.20) |
| C (Remote) | 900 + 150 × 12 = 900 + 1800 | 2700 ($27.00) |

## 18 kg parcel

| Zone | Calculation | Quote |
|---|---|---|
| A (Metro) | 500 + 80 × 18 = 500 + 1440 | 1940 ($19.40) |
| B (Regional) | 700 + 110 × 18 = 700 + 1980 | 2680 ($26.80) |
| C (Remote) | 900 + 150 × 18 = 900 + 2700 | 3600 ($36.00) |

These values match `quote()` in `shipping/quote.py`, which I ran to check them.
