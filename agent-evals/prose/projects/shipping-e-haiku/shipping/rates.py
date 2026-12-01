"""Rate card. Transcribed from docs/RATES.md (Finance owns it). Keep in sync."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_THRESHOLD_KG = 15  # parcels over this many kg pay the surcharge
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30  # parcels over this are not accepted
