"""Rate card. Generated from docs/RATES.md (Finance owns it). Do not edit by hand."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 15  # parcels over this add HEAVY_SURCHARGE_CENTS
MAX_WEIGHT_KG = 30  # parcels over this are not accepted
