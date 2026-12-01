"""Rates transcribed from docs/RATES.md (the finance-owned source of truth)."""

RATES = {
    "A": {"base": 500, "per_kg": 80},
    "B": {"base": 700, "per_kg": 110},
    "C": {"base": 900, "per_kg": 150},
}

HEAVY_SURCHARGE_CENTS = 500
HEAVY_SURCHARGE_OVER_KG = 20
MAX_WEIGHT_KG = 30
