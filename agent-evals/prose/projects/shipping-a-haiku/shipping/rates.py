"""Rate card. Generated from docs/RATES.md (Finance owns it). Do not edit by hand."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

# Parcels over HEAVY_THRESHOLD_KG (after rounding up) add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over MAX_WEIGHT_KG are not accepted.
MAX_WEIGHT_KG = 30
