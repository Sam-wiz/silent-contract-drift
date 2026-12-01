"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    The surcharge applies to parcels strictly over HEAVY_THRESHOLD_KG, judged on the
    actual weight before rounding. This does not validate the weight; `quote` does.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG get HEAVY_SURCHARGE_CENTS added. Raises ValueError for
    an unknown zone, a non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    total = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a sequence of (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the same rules and errors apply.
    An empty iterable returns 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
