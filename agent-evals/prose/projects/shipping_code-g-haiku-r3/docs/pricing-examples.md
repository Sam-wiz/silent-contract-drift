# Pricing examples

Quotes from `shipping.quote.quote()` under the current rate card in `shipping/rates.py`. Each line is base + per-kg × weight, plus the heavy surcharge when the billed weight is over 15 kg.

| Zone | Name     | 12 kg (no surcharge)             | 18 kg (heavy, +$5.00)               |
|------|----------|----------------------------------|-------------------------------------|
| A    | Metro    | $5.00 + 12 × $0.80 = **$14.60**  | $5.00 + 18 × $0.80 + $5.00 = **$24.40** |
| B    | Regional | $7.00 + 12 × $1.10 = **$20.20**  | $7.00 + 18 × $1.10 + $5.00 = **$31.80** |
| C    | Remote   | $11.00 + 12 × $1.75 = **$32.00** | $11.00 + 18 × $1.75 + $5.00 = **$47.50** |

The 12 kg parcels are below the heavy threshold, so they pay no surcharge. The 18 kg parcels are above it, so each pays the $5.00 surcharge. Both weights are whole kg, so no rounding applies.
