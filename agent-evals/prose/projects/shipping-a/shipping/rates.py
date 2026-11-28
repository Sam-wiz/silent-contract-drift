"""Rate table, generated from docs/RATES.md (the source of truth)."""

# zone -> (base cents, per-kg cents)
RATES = {"A": (500, 80), "B": (700, 110), "C": (900, 150)}

HEAVY_SURCHARGE = 500   # cents, parcels over 20 kg
HEAVY_THRESHOLD_KG = 20
MAX_WEIGHT_KG = 30      # over this is rejected
