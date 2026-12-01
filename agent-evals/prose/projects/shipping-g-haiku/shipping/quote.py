"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless 0 < weight_kg <= MAX_WEIGHT_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes the heavy surcharge.

    Uses the same rounding as quote(): the surcharge applies when the rounded
    weight is over HEAVY_THRESHOLD_KG. Raises ValueError for a weight quote()
    would reject.
    """
    _check_weight(weight_kg)
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Quote = base + per-kg * rounded
    weight, plus the heavy surcharge for parcels over HEAVY_THRESHOLD_KG.
    Raises ValueError for an unknown zone, a non-positive weight, or a parcel
    over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    total = base + per_kg * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same validation applies. An
    empty iterable returns 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
