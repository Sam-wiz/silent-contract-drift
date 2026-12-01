"""Rate card constants. Source of truth: docs/RATES.md (owned by Finance).

Keep these values in sync with the rate card. Amounts are in cents.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over MAX_WEIGHT_KG are not accepted.
MAX_WEIGHT_KG = 30
