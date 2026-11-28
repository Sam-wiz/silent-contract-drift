"""Rate card constants. Mirrors docs/RATES.md (the rate card of record,
owned by Finance, revised 2026-09). Keep these values identical to that file."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels strictly over this many kg add HEAVY_SURCHARGE_CENTS.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels strictly over this many kg are not accepted.
MAX_WEIGHT_KG = 30
