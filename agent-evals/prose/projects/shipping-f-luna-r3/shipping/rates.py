"""Rate card generated from docs/RATES.md."""

RATES = {
    "A": {"base_cents": 500, "per_kg_cents": 80},
    "B": {"base_cents": 700, "per_kg_cents": 110},
    "C": {"base_cents": 1100, "per_kg_cents": 175},
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_SURCHARGE_OVER_KG = 15
MAX_WEIGHT_KG = 30
