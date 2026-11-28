"""Rate card. Transcribed from docs/RATES.md (Finance owns it); keep in sync.

All money is in cents. Revised 2026-09: zone C repriced; heavy threshold lowered.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_THRESHOLD_KG = 15
MAX_WEIGHT_KG = 30
