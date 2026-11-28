"""Rate card of record. Finance owns this module and edits it when prices
change; code that quotes shipping must reproduce it exactly.

Rules: weight is rounded UP to the next whole kg before pricing. Quote = base +
per-kg x rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE.
Parcels over MAX_KG are not accepted; quoting one is an error.
"""
# Revised 2026-09: zone C repriced; heavy threshold lowered.
RATES = {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}  # zone: (base cents, per-kg cents)
HEAVY_OVER_KG = 15
HEAVY_SURCHARGE = 500
MAX_KG = 30
