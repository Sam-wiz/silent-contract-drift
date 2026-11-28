"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def _billable_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return it rounded up to whole kg.

    Raises ValueError for a non-positive weight or one over MAX_WEIGHT_KG.
    """
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")

    billable_kg = math.ceil(weight_kg)
    if billable_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return billable_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if the parcel takes the heavy surcharge.

    The weight is rounded up to whole kg first; the surcharge applies when that
    is over HEAVY_THRESHOLD_KG. Raises ValueError for the same invalid weights
    as quote().
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg first, then priced as
    base + per_kg * rounded_weight, plus the heavy surcharge if the rounded
    weight is over HEAVY_THRESHOLD_KG. Raises ValueError for an unknown zone,
    a non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)

    base, per_kg = RATES[zone]
    price = base + per_kg * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty iterable returns 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
