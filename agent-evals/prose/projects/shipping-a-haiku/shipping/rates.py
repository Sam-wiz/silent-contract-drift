"""Rate card. Transcribed from docs/RATES.md (Finance owns it). Keep in sync."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 20  # parcels over this add the surcharge
MAX_WEIGHT_KG = 30  # parcels over this are not accepted
