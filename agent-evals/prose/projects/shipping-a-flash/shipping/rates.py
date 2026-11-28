"""Rate card. Source of truth: docs/RATES.md (Finance owns it)."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (900, 150),
}

HEAVY_SURCHARGE_CENTS = 500  # parcels over 20 kg
MAX_WEIGHT_KG = 30  # over this is an error
