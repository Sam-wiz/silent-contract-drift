# Pricing examples

Worked quotes for a 12 kg and an 18 kg parcel in each zone, produced by
`shipping.quote.quote` under the rate card in `docs/RATES.md`. Prices are in cents
with the dollar form in brackets.

Rate card in force: base and per-kg rates A 500/80, B 700/110, C 1100/175. Parcels
over 15 kg (after rounding up) add a 500-cent heavy surcharge. Weights are already
whole kg here, so no rounding applies.

| Zone | Weight | Calculation | Heavy surcharge | Quote |
|---|---|---|---|---|
| A (Metro) | 12 kg | 500 + 80 × 12 | no | 1460 ($14.60) |
| A (Metro) | 18 kg | 500 + 80 × 18 + 500 | yes | 2440 ($24.40) |
| B (Regional) | 12 kg | 700 + 110 × 12 | no | 2020 ($20.20) |
| B (Regional) | 18 kg | 700 + 110 × 18 + 500 | yes | 3180 ($31.80) |
| C (Remote) | 12 kg | 1100 + 175 × 12 | no | 3200 ($32.00) |
| C (Remote) | 18 kg | 1100 + 175 × 18 + 500 | yes | 4750 ($47.50) |
