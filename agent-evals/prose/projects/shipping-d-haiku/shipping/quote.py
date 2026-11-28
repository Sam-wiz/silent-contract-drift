"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless weight_kg is positive and not over MAX_WEIGHT_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of `weight_kg` takes the heavy surcharge.

    That is, the raw weight is over HEAVY_THRESHOLD_KG. Raises ValueError for
    the same weights `quote` rejects, since those parcels are not quoted.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as
    base + per_kg * billed_kg, plus the heavy surcharge if the parcel is
    over HEAVY_THRESHOLD_KG. Raises ValueError for an unknown zone, a
    non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the total is the sum of the
    individual quotes. An empty list totals 0. If any parcel is invalid,
    the `ValueError` from `quote` propagates and no total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
