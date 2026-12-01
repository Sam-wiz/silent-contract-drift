"""Rate card constants. Generated from docs/RATES.md (Finance owns it).

All money is in cents.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_THRESHOLD_KG = 20  # parcels over this add HEAVY_SURCHARGE
HEAVY_SURCHARGE = 500  # cents
MAX_WEIGHT_KG = 30  # parcels over this are not accepted
