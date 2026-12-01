"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def _billed_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the billed (rounded-up) kg.

    Raises ValueError for a non-positive weight or a parcel over MAX_WEIGHT_KG.
    """
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")

    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """True if a parcel takes the heavy surcharge: billed weight over HEAVY_THRESHOLD_KG.

    Raises ValueError under the same conditions as quote() for the weight.
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel.

    Weight is rounded up to the next whole kg before pricing.
    Raises ValueError for an unknown zone, a non-positive weight,
    or a parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")

    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty iterable totals 0.
    Any error from quote() for a parcel is raised unchanged.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
