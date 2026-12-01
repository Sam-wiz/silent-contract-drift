"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Raises ValueError for an unknown zone, a negative weight, or a parcel
    over the maximum accepted weight.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg < 0:
        raise ValueError("weight must not be negative")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    rounded = math.ceil(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes the heavy surcharge (over 20 kg)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Total price in cents for (zone, weight_kg) pairs, each quoted separately.

    Raises ValueError if any parcel is invalid (see `quote`).
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
