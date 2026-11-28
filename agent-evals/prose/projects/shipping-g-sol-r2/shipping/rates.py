"""Shipping rates transcribed from the Finance rate card in docs/RATES.md."""

# Base charge and per-kilogram charge, both in cents.
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
