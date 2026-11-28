"""Rate card constants. Source of truth: docs/RATES.md (Finance owns it).

Hand-transcribed from docs/RATES.md. If the rate card changes, update this
file to match.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels over this many kg (after no rounding; the raw weight) add the surcharge.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
