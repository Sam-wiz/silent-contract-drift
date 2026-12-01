"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG add the heavy surcharge. Raises ValueError for an
    unknown zone, a non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")

    base, per_kg = RATES[zone]
    kg = math.ceil(weight_kg)
    total = base + per_kg * kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` pays the heavy surcharge (over HEAVY_THRESHOLD_KG).

    This only classifies the weight; it does not check the MAX_WEIGHT_KG limit that quote() enforces.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for a collection of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty collection totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
