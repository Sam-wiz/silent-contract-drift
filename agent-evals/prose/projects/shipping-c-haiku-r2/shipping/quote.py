"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the rounded-up weight, so a parcel is heavy when it rounds to more
    than HEAVY_THRESHOLD_KG kg. Does not validate the weight.
    """
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg before pricing. Quote is
    base + per_kg * rounded weight, plus the heavy surcharge for parcels
    over HEAVY_THRESHOLD_KG. Raises ValueError for an unknown zone, a
    non-positive weight, or a parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    base, per_kg = RATES[zone]
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty iterable totals 0. Any
    invalid parcel raises the same ValueError that quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
