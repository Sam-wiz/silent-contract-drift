"""Rate card. Generated from docs/RATES.md (Finance owns it). All money in cents."""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

# Parcels over this many kg (after rounding up) add the surcharge.
# Revised 2026-09: zone C repriced; heavy threshold lowered from 20 kg.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this many kg are not accepted.
MAX_WEIGHT_KG = 30
