"""Rate card constants. Generated from docs/RATES.md (Finance owns the source).

Keep this in sync with docs/RATES.md; tests/test_smoke.py parses the markdown
table and fails if the two disagree.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over HEAVY_THRESHOLD_KG (rounded weight) add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over MAX_WEIGHT_KG are not accepted.
MAX_WEIGHT_KG = 30
