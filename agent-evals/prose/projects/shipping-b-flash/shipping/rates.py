"""Rate card, generated from docs/RATES.md. Finance owns that file."""

# zone -> (base_cents, per_kg_cents)
RATES = {"A": (500, 80), "B": (700, 110), "C": (900, 150)}

HEAVY_SURCHARGE_CENTS = 500  # parcels over 20 kg
MAX_KG = 30
