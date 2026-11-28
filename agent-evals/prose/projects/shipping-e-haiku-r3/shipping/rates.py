"""Rate card. Generated from docs/RATES.md (Finance owns it). Do not edit by hand;
change docs/RATES.md and regenerate."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 15
MAX_WEIGHT_KG = 30
