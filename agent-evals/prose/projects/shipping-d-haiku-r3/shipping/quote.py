"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the rounded-up kg billed for a parcel, validating the weight.

    Raises ValueError for a non-positive weight or a parcel over the limit.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")

    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_WEIGHT_KG} kg limit")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel takes the heavy surcharge.

    That is the case when its rounded-up weight is over the heavy threshold
    (15 kg). The rule does not depend on zone. Raises ValueError for the same
    invalid weights as `quote`.
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over 15 kg (rounded)
    add the heavy surcharge. Raises ValueError for an unknown zone, a
    non-positive weight, or a parcel over 30 kg.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)

    base, per_kg = RATES[zone]
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a collection of (zone, weight_kg) parcels.

    Each parcel is priced with `quote`, so the rate card rules apply per parcel.
    An empty collection totals 0. Any invalid parcel raises the same ValueError
    that `quote` raises for it.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
