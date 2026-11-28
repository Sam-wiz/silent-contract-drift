"""Rate table generated from docs/RATES.md (finance owns that file).

Zone -> (base cents, per-kg cents). Rules in docs/RATES.md:
weight rounds up to whole kg; >15 kg adds 500 cents; >30 kg rejected.
"""

RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
HEAVY_THRESHOLD_KG = 15
