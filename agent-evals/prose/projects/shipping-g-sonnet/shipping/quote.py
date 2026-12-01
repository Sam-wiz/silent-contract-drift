"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True if a parcel of this weight takes the heavy surcharge.

    The rate card charges parcels strictly over HEAVY_THRESHOLD_KG, judged on
    the actual weight. Weights over MAX_WEIGHT_KG are never quoted, so the
    surcharge never applies to them in practice; this does not validate.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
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


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total in cents for (zone, weight_kg) pairs.

    Each parcel is quoted individually per the rate card (own base, rounding
    and surcharge) and the quotes are summed. Any invalid parcel raises
    ValueError. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
