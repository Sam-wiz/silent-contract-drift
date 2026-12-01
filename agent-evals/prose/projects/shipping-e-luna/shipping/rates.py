"""Rates and limits from the finance-owned ``docs/RATES.md`` rate card."""

# Zone: (base charge in cents, charge per rounded kilogram in cents).
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_SURCHARGE_OVER_KG = 15
MAX_WEIGHT_KG = 30
