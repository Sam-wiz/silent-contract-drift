"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    The rate card applies the surcharge to parcels strictly over 15 kg, using
    the raw weight (not the rounded one). Exactly 15 kg is not heavy. This does
    not validate the weight; quote() rejects parcels over 30 kg.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Quote = base + per-kg * rounded
    weight, plus the heavy surcharge for parcels over the heavy threshold
    (15 kg). Raises ValueError for unknown zones, non-positive weights, and
    parcels over 30 kg.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    total = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
