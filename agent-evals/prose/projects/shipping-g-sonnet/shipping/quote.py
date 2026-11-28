"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Raises ValueError for an unknown zone, non-positive weight, or a parcel
    over the maximum weight.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    rounded = math.ceil(weight_kg)
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge (over the threshold).

    Uses the actual weight, not the rounded one. Does not validate the
    weight; quote() rejects parcels over the maximum.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is quoted independently, so any invalid parcel raises
    ValueError. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
