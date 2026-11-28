"""Rate card constants, generated from docs/RATES.md (the source of truth).

Matches the card as revised 2026-09. If the rate card changes, update this
file to match it.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15  # parcels over this add HEAVY_SURCHARGE
HEAVY_SURCHARGE = 500  # cents
MAX_WEIGHT_KG = 30  # parcels over this are not accepted
