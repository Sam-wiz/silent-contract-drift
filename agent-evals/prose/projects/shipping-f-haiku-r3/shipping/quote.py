"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Return the weight billed under the rate card: rounded up to whole kg.

    Raises ValueError for a non-positive weight or a parcel over MAX_WEIGHT_KG.
    Rounding up preserves the thresholds: ceil(w) > T exactly when w > T.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    billable_kg = math.ceil(weight_kg)
    if billable_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return billable_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    That is when the billed (rounded-up) weight is over HEAVY_THRESHOLD_KG.
    Raises ValueError for the same invalid weights as quote().
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` weighing `weight_kg`.

    Weight is rounded up to the next whole kg before pricing:
    quote = base + per_kg * rounded_weight, plus HEAVY_SURCHARGE_CENTS when
    is_heavy() is True.

    Raises ValueError for an unknown zone, a non-positive weight, or a parcel
    over MAX_WEIGHT_KG (not accepted).
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)

    base, per_kg = RATES[zone]
    total = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty list totals 0. If any parcel
    is invalid, the error from quote() propagates and no total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
