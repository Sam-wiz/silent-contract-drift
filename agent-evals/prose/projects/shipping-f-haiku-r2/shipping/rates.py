"""Rate card constants. Mirrors docs/RATES.md (revised 2026-09), which is the
source of truth and is owned by Finance. Change the rate card there first, then here."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels strictly over this many kg (before rounding) pay the surcharge.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
