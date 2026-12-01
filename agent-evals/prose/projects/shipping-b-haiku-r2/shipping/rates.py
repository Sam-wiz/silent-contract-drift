"""Rate card. Source of truth: docs/RATES.md (Finance owns it).

Keep this in sync with the rate card. All money is in cents.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels heavier than this (after rounding up) pay the surcharge.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels heavier than this (after rounding up) are not accepted.
MAX_WEIGHT_KG = 30
