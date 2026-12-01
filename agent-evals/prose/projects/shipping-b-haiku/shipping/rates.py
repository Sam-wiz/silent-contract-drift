"""Rate card. Mirrors docs/RATES.md, revised 2026-09 (Finance owns it); keep in sync."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 15  # parcels over this weight pay the surcharge
MAX_WEIGHT_KG = 30  # parcels over this weight are not accepted
