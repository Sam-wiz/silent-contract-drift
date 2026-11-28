"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Return the rounded-up whole-kg weight used for pricing.

    Raises ValueError for a non-positive weight or a parcel over 30 kg.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    kg = math.ceil(weight_kg)
    if kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_WEIGHT_KG} kg limit")
    return kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    The surcharge applies when the rounded-up weight is over 15 kg.
    Raises ValueError for the same weights `quote` rejects.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Price is base + per_kg * kg,
    plus the heavy surcharge when the rounded weight is over 15 kg.
    Raises ValueError for an unknown zone, a non-positive weight, or a
    parcel over 30 kg (not accepted).
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    kg = _billable_kg(weight_kg)

    base, per_kg = RATES[zone]
    cents = base + per_kg * kg
    if kg > HEAVY_THRESHOLD_KG:
        cents += HEAVY_SURCHARGE_CENTS
    return cents


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a sequence of (zone, weight_kg) pairs.

    Each parcel is priced by `quote`, so the same rules and errors apply.
    An empty sequence totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
