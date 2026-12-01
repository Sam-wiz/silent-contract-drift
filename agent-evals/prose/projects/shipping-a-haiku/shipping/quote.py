"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Round weight up to whole kg and validate it against the accepted range."""
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    billable_kg = math.ceil(weight_kg)
    if billable_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return billable_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the same rounding and validation as quote(), so it raises ValueError
    for non-positive or over-limit weights.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG get a surcharge. Parcels over MAX_WEIGHT_KG raise.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total in cents for (zone, weight_kg) pairs, priced per parcel.

    An empty iterable totals 0. Any invalid parcel raises ValueError, as in quote().
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
