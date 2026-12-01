"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge: actual weight over 20 kg.

    Judged on the actual weight, not the rounded one, so 20 kg is not heavy
    and 20.1 kg is. Does not validate the weight; quote() rejects parcels over
    the maximum, which are never surcharged because they are never accepted.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Raises ValueError for an unknown zone, non-positive weight, or a parcel
    over the maximum accepted weight.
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


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total in cents for (zone, weight_kg) pairs.

    Each parcel is priced on its own per the rate card (own base, rounding and
    heavy surcharge) and the prices are summed. An empty list totals 0. Any
    invalid parcel raises ValueError, as in quote().
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
