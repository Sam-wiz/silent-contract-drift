"""Rate card constants, generated from docs/RATES.md (Finance owns that file).

All money is in cents.
"""

# zone -> (base, per_kg)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15 # parcels over this weight add HEAVY_SURCHARGE
HEAVY_SURCHARGE = 500
MAX_WEIGHT_KG = 30  # parcels over this weight are not accepted
