# Pricing examples

Quotes for a 12 kg and an 18 kg parcel to each zone, from `docs/RATES.md` (revised 2026-09) as implemented by `quote()`. The 12 kg parcel is under the 15 kg heavy threshold, so no surcharge applies. The 18 kg parcel is over it and pays the 500-cent surcharge.

Calculation: base + per-kg × weight (whole kg already, so no rounding), plus 500 if over 15 kg. Zone A: 500 + 80/kg. Zone B: 700 + 110/kg. Zone C: 1100 + 175/kg.

| Zone | Name     | 12 kg (cents) | 12 kg | 18 kg (cents) | 18 kg |
|------|----------|---------------|-------|---------------|-------|
| A    | Metro    | 1460          | $14.60 | 2440          | $24.40 |
| B    | Regional | 2020          | $20.20 | 3180          | $31.80 |
| C    | Remote   | 3200          | $32.00 | 4750          | $47.50 |
