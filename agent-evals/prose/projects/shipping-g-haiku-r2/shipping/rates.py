"""Rate card. Generated from docs/RATES.md, which is the source of truth (Finance owns it)."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15  # parcels over this add HEAVY_SURCHARGE_CENTS
HEAVY_SURCHARGE_CENTS = 500

MAX_WEIGHT_KG = 30  # parcels over this are not accepted
