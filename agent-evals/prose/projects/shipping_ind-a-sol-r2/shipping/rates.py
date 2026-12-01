"""Shipping rates generated from docs/RATES.md."""

# Each entry contains the base charge and per-kilogram charge in cents.
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
