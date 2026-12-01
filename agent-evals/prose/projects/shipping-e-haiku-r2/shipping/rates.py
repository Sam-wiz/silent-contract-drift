"""Rate card. Generated from docs/RATES.md (source of truth, owned by Finance).

All money is in cents.
"""

# Zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over this many kg add HEAVY_SURCHARGE.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE = 500

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
