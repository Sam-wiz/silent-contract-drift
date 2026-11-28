"""Rate card constants. Source of truth: docs/RATES.md (Finance owns it).

Keep these values in sync with the rate card. Amounts are in cents.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over this many kg add HEAVY_SURCHARGE cents.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE = 500

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
