"""Rate card from docs/RATES.md. Finance owns it — keep in sync."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_THRESHOLD_KG = 20  # over this adds HEAVY_SURCHARGE_CENTS
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30  # over this is not accepted
