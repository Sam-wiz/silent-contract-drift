"""Rate card constants. Source of truth: docs/RATES.md (owned by Finance).

Keep this file in step with docs/RATES.md; do not change values here alone.
"""

# zone -> (base cents, per-kg cents)
RATES = {
    "A": {"base_cents": 500, "per_kg_cents": 80},
    "B": {"base_cents": 700, "per_kg_cents": 110},
    "C": {"base_cents": 1100, "per_kg_cents": 175},
}

# Parcels over this weight (kg) add the heavy surcharge.
HEAVY_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this weight (kg) are not accepted.
MAX_WEIGHT_KG = 30
