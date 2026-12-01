"""Rates from the Finance rate card in docs/RATES.md."""

# Each entry is (base cents, cents per kg).
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
