"""Rate card. Generated from docs/RATES.md (finance owns that file).

Amounts are integer cents. Weights are kilograms.
Matches the card revised 2026-09 (zone C repriced; heavy threshold lowered).
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over this weight (kg) add HEAVY_SURCHARGE cents.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE = 500

# Parcels over this weight (kg) are not accepted.
MAX_WEIGHT_KG = 30
