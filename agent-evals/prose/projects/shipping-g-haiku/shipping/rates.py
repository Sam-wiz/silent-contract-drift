"""Rate card. Generated from docs/RATES.md (Finance owns the source of truth).

All money is in cents.
"""

# zone -> (base cents, per-kg cents). Revised 2026-09: zone C repriced.
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels heavier than this (kg) add HEAVY_SURCHARGE_CENTS. Revised 2026-09: lowered from 20.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels heavier than this (kg) are not accepted.
MAX_WEIGHT_KG = 30
