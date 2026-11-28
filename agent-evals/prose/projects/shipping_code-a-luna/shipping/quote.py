"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether rounded weight exceeds the heavy surcharge threshold."""
    return math.ceil(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone}")
    if not math.isfinite(weight_kg) or weight_kg < 0:
        raise ValueError("weight must be a finite, non-negative number")

    rounded_kg = math.ceil(weight_kg)
    if rounded_kg > MAX_KG:
        raise ValueError(f"parcels over {MAX_KG} kg are not accepted")

    base, per_kg = RATES[zone]
    total = base + per_kg * rounded_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for a collection of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
