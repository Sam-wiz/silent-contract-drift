"""Rate card constants. Generated from docs/RATES.md (Finance owns that file).

All money is in integer cents.
"""

# zone -> base charge and per-kg charge, in cents
RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 900, "per_kg": 150},
}

# Parcels over this weight (kg) add the heavy surcharge.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this weight (kg) are not accepted.
MAX_WEIGHT_KG = 30
