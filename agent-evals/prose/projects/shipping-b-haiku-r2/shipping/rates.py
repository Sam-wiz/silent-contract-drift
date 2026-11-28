"""Rate card constants. Transcribed by hand from docs/RATES.md (Finance owns it).

Keep this file in sync with docs/RATES.md: change the rate card there first.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels over HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over MAX_KG are not accepted.
MAX_KG = 30
