"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping quote in cents.

    Weight is rounded up to the next whole kg. Parcels over 20 kg add a
    surcharge; parcels over 30 kg raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    rounded = math.ceil(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge (strictly over 20 kg)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total in cents for (zone, weight_kg) pairs.

    Each parcel is priced independently with quote(), so the base, rounding
    and heavy surcharge apply per parcel. Any invalid parcel raises ValueError.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
