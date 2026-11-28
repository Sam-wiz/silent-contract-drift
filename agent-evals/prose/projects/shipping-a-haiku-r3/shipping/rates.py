"""Rate card constants. Source of truth: docs/RATES.md (Finance owns it).

Keep these in step with the rate card. All money is in cents.
"""

RATES = {
    "A": {"base_cents": 500, "per_kg_cents": 80},
    "B": {"base_cents": 700, "per_kg_cents": 110},
    "C": {"base_cents": 900, "per_kg_cents": 150},
}

# Parcels over this weight (kg) add the heavy surcharge.
HEAVY_THRESHOLD_KG = 20
HEAVY_SURCHARGE_CENTS = 500

# Parcels over this weight (kg) are not accepted.
MAX_WEIGHT_KG = 30
