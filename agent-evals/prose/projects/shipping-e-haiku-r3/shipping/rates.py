"""Rate card. Mirrors docs/RATES.md, which is the source of truth (owned by Finance).

Money is in cents. RATES maps zone -> (base_cents, per_kg_cents).
"""

RATES = {
    "A": (500, 80),
    "B": (700, 110),
    "C": (1100, 175),
}

HEAVY_SURCHARGE_KG = 15  # parcels over this weight pay the surcharge
HEAVY_SURCHARGE_CENTS = 500
MAX_WEIGHT_KG = 30  # parcels over this weight are not accepted
