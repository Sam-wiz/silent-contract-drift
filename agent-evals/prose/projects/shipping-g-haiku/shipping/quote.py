"""Shipping quotes. Prices come from docs/RATES.md, via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the whole kg a parcel is billed at, rounding up.

    Raises ValueError for non-positive weights (including NaN) and for parcels
    over MAX_WEIGHT_KG, since those are not accepted.
    """
    if not weight_kg > 0:  # also rejects NaN
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r} kg")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel takes the heavy surcharge.

    Uses the billed (rounded-up) weight: parcels over HEAVY_THRESHOLD_KG are
    heavy. Raises ValueError for the same weights quote() rejects.
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG (after rounding) add HEAVY_SURCHARGE_CENTS. Parcels over
    MAX_WEIGHT_KG (after rounding) are rejected with ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")

    billed_kg = _billed_kg(weight_kg)
    rate = RATES[zone]
    cents = rate["base"] + rate["per_kg"] * billed_kg
    if billed_kg > HEAVY_THRESHOLD_KG:
        cents += HEAVY_SURCHARGE_CENTS
    return cents


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rounding, surcharge and
    validation rules apply. An empty iterable totals 0. A ValueError from any
    parcel is raised unchanged.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
