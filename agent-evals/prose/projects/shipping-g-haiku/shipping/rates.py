"""Rate card constants. Generated from docs/RATES.md (finance owns that file).

Edit docs/RATES.md first, then mirror the change here.
"""

# Zone -> base charge and per-kg charge, in cents.
RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 1100, "per_kg": 175},
}

# Parcels over this many kg (after rounding up) add the surcharge.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this many kg (after rounding up) are not accepted.
MAX_WEIGHT_KG = 30
