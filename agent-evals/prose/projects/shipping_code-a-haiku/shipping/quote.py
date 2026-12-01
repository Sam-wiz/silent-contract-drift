"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg
    x rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE. Parcels
    over MAX_KG are rejected with ValueError, as are unknown zones and
    non-positive weights.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")

    billed_kg = math.ceil(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the rounded-up weight, as quote() does: a parcel takes the surcharge
    when its billed weight is over HEAVY_OVER_KG.
    """
    return math.ceil(weight_kg) > HEAVY_OVER_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same errors apply. An empty
    iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
