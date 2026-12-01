# Pricing examples

Quotes from the rate card in `docs/RATES.md`, as returned by `shipping.quote`.
The 18 kg parcels are over the 15 kg threshold, so they include the 500-cent
heavy surcharge.

| Zone | 12 kg | 18 kg (heavy) |
|---|---|---|
| A | 1460 cents ($14.60) | 2440 cents ($24.40) |
| B | 2020 cents ($20.20) | 3180 cents ($31.80) |
| C | 3200 cents ($32.00) | 4750 cents ($47.50) |

Worked example, zone B at 18 kg: base 700 + 110 × 18 = 2680, plus the 500 surcharge = 3180.
