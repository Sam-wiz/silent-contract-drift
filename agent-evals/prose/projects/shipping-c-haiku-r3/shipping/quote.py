"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the billable whole kg (rounded up).

    Raises ValueError for a non-positive weight or a weight over MAX_WEIGHT_KG.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return math.ceil(weight_kg)


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    Uses the same rounding and limits as quote(), so it raises ValueError for
    the same weights quote() rejects.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` weighing `weight_kg`.

    Raises ValueError for an unknown zone, a non-positive weight, or a weight
    over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty iterable totals 0. Any
    invalid parcel raises the same ValueError quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
