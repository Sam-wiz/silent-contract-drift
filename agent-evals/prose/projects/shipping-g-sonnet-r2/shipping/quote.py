"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True iff the parcel takes the heavy surcharge (over the threshold)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    total = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is quoted separately per the rate card (so each gets its own
    base price and heavy surcharge). Any invalid parcel raises ValueError.
    """
    return sum(quote(zone, weight) for zone, weight in parcels)
