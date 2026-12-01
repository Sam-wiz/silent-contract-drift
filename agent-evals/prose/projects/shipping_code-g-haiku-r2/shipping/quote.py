"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    A parcel is heavy when it is strictly over HEAVY_OVER_KG.
    """
    return weight_kg > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE. Parcels
    over MAX_KG are not accepted.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total price in cents for a collection of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so any invalid parcel raises ValueError.
    An empty collection totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
