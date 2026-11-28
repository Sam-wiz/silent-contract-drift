"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over HEAVY_THRESHOLD_KG
    get HEAVY_SURCHARGE_CENTS added. Parcels over MAX_WEIGHT_KG raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of weight_kg takes the heavy surcharge (strictly over HEAVY_THRESHOLD_KG)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty iterable returns 0. An invalid
    parcel raises the same ValueError as quote().
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
