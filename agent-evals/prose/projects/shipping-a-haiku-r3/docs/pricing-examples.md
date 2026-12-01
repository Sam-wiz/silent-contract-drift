# Pricing examples

Quotes from `quote()` in `shipping/quote.py`, worked from the rate card in `docs/RATES.md`. Amounts are in cents; the dollar value is in brackets.

Neither parcel is over 20 kg, so no heavy surcharge applies.

| Zone | Name | 12 kg | 18 kg |
|---|---|---|---|
| A | Metro | 1460 ($14.60) | 1940 ($19.40) |
| B | Regional | 2020 ($20.20) | 2680 ($26.80) |
| C | Remote | 2700 ($27.00) | 3600 ($36.00) |

Working for zone A at 12 kg: base 500 + 80 × 12 = 1460.
