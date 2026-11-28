"""Rate card, transcribed from docs/RATES.md (Finance owns it; that file is the source of truth).

Amounts are in cents.
"""

# Zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over this many kg (after rounding up) add the surcharge.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this many kg (after rounding up) are not accepted.
MAX_WEIGHT_KG = 30
