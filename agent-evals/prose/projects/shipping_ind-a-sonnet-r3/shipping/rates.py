"""Rate card constants. Generated from docs/RATES.md (the source of truth).

If the rate card changes, update this file to match it.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_THRESHOLD_KG = 20  # parcels over this weight add the surcharge
HEAVY_SURCHARGE = 500  # cents
MAX_WEIGHT_KG = 30  # parcels over this weight are not accepted
