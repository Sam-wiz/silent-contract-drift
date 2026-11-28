"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE_CENTS. Raises ValueError for an
    unknown zone, a non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    Applies to parcels strictly over HEAVY_THRESHOLD_KG, measured before rounding.
    This is a pure predicate: it does not check the 30 kg maximum or zone validity.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same validation applies. An empty
    list totals 0. Any invalid parcel raises ValueError and nothing is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
