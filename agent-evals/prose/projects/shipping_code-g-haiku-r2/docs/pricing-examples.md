# Pricing examples

Quotes from `quote(zone, weight_kg)` under the current rate card in `shipping/rates.py` (revised 2026-09). Prices are in cents with the dollar form in brackets.

The 18 kg parcels are over the 15 kg heavy threshold, so each includes the 500-cent heavy surcharge. The 12 kg parcels do not.

| Zone | Name | 12 kg | 18 kg (heavy) |
|------|----------|---------------|----------------|
| A | Metro | 1460 ($14.60) | 2440 ($24.40) |
| B | Regional | 2020 ($20.20) | 3180 ($31.80) |
| C | Remote | 3200 ($32.00) | 4750 ($47.50) |

Worked example, zone A at 18 kg: base 500 + 80 × 18 + heavy surcharge 500 = 2440.
