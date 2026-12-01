"""Shipping rates from docs/RATES.md, in cents and kilograms."""

# Each entry contains the base charge and the charge per kilogram.
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
