"""Rate card. Generated from docs/RATES.md, which is the source of truth (Finance owns it).

All money is in cents.
"""
from typing import NamedTuple


class Rate(NamedTuple):
    base: int  # cents
    per_kg: int  # cents per whole kg


RATES = {
    "A": Rate(base=500, per_kg=80),
    "B": Rate(base=700, per_kg=110),
    "C": Rate(base=1100, per_kg=175),
}

HEAVY_THRESHOLD_KG = 15  # parcels over this many kg pay the surcharge
HEAVY_SURCHARGE = 500  # cents
MAX_WEIGHT_KG = 30  # parcels over this many kg are not accepted
