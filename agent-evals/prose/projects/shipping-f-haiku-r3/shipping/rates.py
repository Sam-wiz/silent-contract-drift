"""Rate card. Generated from docs/RATES.md, which is the source of truth (Finance owns it).

Do not edit these values by hand without updating docs/RATES.md first.
"""

# zone -> base charge and per-kg charge, in cents
RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 1100, "per_kg": 175},
}

# Parcels strictly over this many kg add the heavy surcharge.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE = 500  # cents

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
