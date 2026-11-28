"""Rate card constants. Generated from docs/RATES.md (Finance owns the source).

Values are in cents. RATES maps zone -> (base_cents, per_kg_cents).
"""

RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 15
MAX_WEIGHT_KG = 30
