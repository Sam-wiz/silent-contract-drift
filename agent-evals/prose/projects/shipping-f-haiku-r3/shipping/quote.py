"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the whole kg it is billed at.

    Raises ValueError for a non-positive weight or a weight over MAX_WEIGHT_KG.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return math.ceil(weight_kg)


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    Uses the same rounding and validation as quote(), so it raises the same
    ValueError for a non-positive weight or a weight over MAX_WEIGHT_KG.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` weighing `weight_kg`.

    Weight is rounded up to the next whole kg, then priced as
    base + per_kg * rounded_weight, plus HEAVY_SURCHARGE if the parcel is
    over HEAVY_THRESHOLD_KG. Raises ValueError for an unknown zone, a
    non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)
    rate = RATES[zone]
    price = rate["base"] + rate["per_kg"] * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is priced independently with quote(), so rounding and the
    heavy surcharge apply per parcel. An empty iterable totals 0. Any invalid
    parcel raises the same ValueError as quote().
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
