"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless the weight is positive and not over MAX_WEIGHT_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in ``zone``.

    Weight is rounded up to the next whole kg, then priced as
    base + per_kg * rounded_weight. Parcels over HEAVY_THRESHOLD_KG add the
    heavy surcharge. Raises ValueError for an unknown zone, a non-positive
    weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    rate = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    total = rate["base_cents"] + rate["per_kg_cents"] * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the same rounding as ``quote``: the surcharge applies when the
    weight rounded up to whole kg is over HEAVY_THRESHOLD_KG. Raises
    ValueError for a non-positive weight or one over MAX_WEIGHT_KG.
    """
    _check_weight(weight_kg)
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for ``(zone, weight_kg)`` pairs.

    Each parcel is priced with ``quote``, so the same rules and ValueError
    cases apply. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
