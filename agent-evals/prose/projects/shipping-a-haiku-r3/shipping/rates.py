"""Rate card. Generated from docs/RATES.md (Finance owns it); keep in sync."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels strictly over this weight add the surcharge.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this weight are not accepted.
MAX_WEIGHT_KG = 30
