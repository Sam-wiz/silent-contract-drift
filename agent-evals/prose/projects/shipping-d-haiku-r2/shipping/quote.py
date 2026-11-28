"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless 0 < weight_kg <= MAX_WEIGHT_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of `weight_kg` takes the heavy surcharge.

    The surcharge applies to parcels over HEAVY_THRESHOLD_KG by actual weight,
    the same test `quote` uses. Raises ValueError for the same weights `quote`
    rejects (non-positive or over MAX_WEIGHT_KG), since those are not priced.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG (by actual weight) add HEAVY_SURCHARGE_CENTS. Raises
    ValueError for an unknown zone, a non-positive weight, or a weight over
    MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    total = base + per_kg * billable_kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for `(zone, weight_kg)` pairs.

    Each parcel is priced independently with `quote`, so the heavy surcharge
    applies per parcel. An empty iterable totals 0. If any parcel is invalid,
    the ValueError from `quote` propagates and no partial total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
