"""Rate card constants. Generated from docs/RATES.md (finance owns it).

If the rate card changes, update this file to match.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15 # parcels strictly over this add the surcharge
HEAVY_SURCHARGE = 500  # cents
MAX_WEIGHT_KG = 30  # parcels strictly over this are rejected
