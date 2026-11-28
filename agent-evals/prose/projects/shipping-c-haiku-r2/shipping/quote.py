"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless 0 < weight_kg <= MAX_WEIGHT_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted: {weight_kg!r}")


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE. Raises ValueError for an unknown
    zone, a non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of weight_kg takes the heavy surcharge.

    That is any parcel over HEAVY_THRESHOLD_KG. Raises ValueError for a
    non-positive weight or one over MAX_WEIGHT_KG, the same as quote().
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so any invalid parcel raises the same
    ValueError. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
