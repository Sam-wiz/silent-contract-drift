"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError if weight_kg is non-positive or over MAX_WEIGHT_KG."""
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over MAX_WEIGHT_KG
    raise ValueError, as do unknown zones and non-positive weights.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    price = base + per_kg * billed_kg
    if billed_kg > HEAVY_THRESHOLD_KG:
        price += HEAVY_SURCHARGE_CENTS
    return price


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the rounded-up weight, so any parcel over HEAVY_THRESHOLD_KG after
    rounding is heavy. Raises ValueError for weights quote() would reject.
    """
    _check_weight(weight_kg)
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so any invalid parcel raises
    ValueError. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
