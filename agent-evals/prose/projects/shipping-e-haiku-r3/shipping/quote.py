"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_SURCHARGE_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> int:
    """Validate a parcel weight and return it rounded up to whole kg."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return math.ceil(weight_kg)


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Quote = base + per_kg * kg,
    plus HEAVY_SURCHARGE_CENTS when the parcel is over HEAVY_SURCHARGE_KG.
    Raises ValueError for an unknown zone, a non-positive weight, or a
    parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    kg = _check_weight(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel takes the heavy surcharge.

    That is the case when its weight, rounded up to whole kg, is over
    HEAVY_SURCHARGE_KG. Raises ValueError under the same conditions as quote().
    """
    return _check_weight(weight_kg) > HEAVY_SURCHARGE_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
