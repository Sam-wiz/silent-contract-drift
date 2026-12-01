"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> int:
    """Validate a parcel weight and return it rounded up to whole kg."""
    if weight_kg < 0:
        raise ValueError(f"weight must not be negative: {weight_kg}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg}")
    return math.ceil(weight_kg)


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    The check uses the rounded-up weight, so anything over 15 kg after
    rounding is heavy. Raises ValueError for negative or over-limit weights,
    as quote() does.
    """
    return _check_weight(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over 15 kg carry a
    500-cent surcharge. Parcels over 30 kg raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total in cents for a collection of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty collection totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
