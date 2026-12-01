"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the rounded-up billable weight, raising ValueError if not accepted."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")

    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_KG} kg limit")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the same rounded-up weight as quote(). Raises ValueError for weights
    quote() would reject.
    """
    return _billed_kg(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE. Parcels over
    MAX_KG are not accepted and raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)

    base, per_kg = RATES[zone]
    cents = base + per_kg * billed_kg
    if billed_kg > HEAVY_OVER_KG:
        cents += HEAVY_SURCHARGE
    return cents


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
