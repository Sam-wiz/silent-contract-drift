"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to a whole kg; parcels over 15 kg add a surcharge;
    parcels over 30 kg raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    rounded = math.ceil(weight_kg)
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    True for parcels over the heavy threshold (15 kg). This does not check
    the acceptance limit: parcels over 30 kg are rejected by quote().
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is priced separately with quote(); any invalid parcel raises
    ValueError. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
