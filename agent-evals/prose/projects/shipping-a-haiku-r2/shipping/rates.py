"""Rate card. Generated from docs/RATES.md (Finance owns the source). All money in cents."""

# Zone -> base charge and per-kg charge, in cents.
RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 900, "per_kg": 150},
}

# Parcels over HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE once.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE = 500

# Parcels over MAX_WEIGHT_KG are not accepted.
MAX_WEIGHT_KG = 30
