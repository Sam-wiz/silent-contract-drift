"""Shipping rates transcribed from the Finance-owned docs/RATES.md."""

RATES = {
    "A": {"base_cents": 500, "per_kg_cents": 80},
    "B": {"base_cents": 700, "per_kg_cents": 110},
    "C": {"base_cents": 900, "per_kg_cents": 150},
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_SURCHARGE_THRESHOLD_KG = 20
MAX_WEIGHT_KG = 30
