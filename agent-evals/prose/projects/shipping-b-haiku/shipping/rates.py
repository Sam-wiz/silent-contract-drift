"""Rate card constants, transcribed by hand from docs/RATES.md (Finance owns that file).

There is no generator. When docs/RATES.md changes, update these values to match.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels strictly over this many kg add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels strictly over this many kg are not accepted.
MAX_WEIGHT_KG = 30
