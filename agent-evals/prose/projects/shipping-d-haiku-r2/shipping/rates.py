"""Rate card constants. Generated from docs/RATES.md (Finance owns it).

Do not edit these values here; change docs/RATES.md and regenerate.
"""

# Zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels strictly over this many kg add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels strictly over this many kg are not accepted.
MAX_WEIGHT_KG = 30
