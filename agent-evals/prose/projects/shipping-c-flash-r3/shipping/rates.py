"""Rate card of record: docs/RATES.md. Finance owns it."""

RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 1100, "per_kg": 175},
}

HEAVY_SURCHARGE_CENTS = 500  # parcels over HEAVY_KG add this
HEAVY_KG = 15
MAX_WEIGHT_KG = 30
