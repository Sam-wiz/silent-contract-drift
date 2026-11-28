"""Rates transcribed from the finance-owned docs/RATES.md rate card."""

RATES = {
    "A": {"base_cents": 500, "per_kg_cents": 80},
    "B": {"base_cents": 700, "per_kg_cents": 110},
    "C": {"base_cents": 1100, "per_kg_cents": 175},
}

HEAVY_SURCHARGE_THRESHOLD_KG = 15
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30
