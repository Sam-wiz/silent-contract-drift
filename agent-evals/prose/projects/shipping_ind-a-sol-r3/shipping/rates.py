"""Rates transcribed from Finance's rate card in docs/RATES.md."""

# Each entry contains the base charge and per-kilogram charge in cents.
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
