"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the billed weight: rounded up to whole kg. Raises ValueError if
    the weight is not positive or is over MAX_KG."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the billed (rounded-up) weight, so the answer matches quote(). Raises
    ValueError under the same rules as quote().
    """
    return _billed_kg(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded UP to the next whole kg before pricing. The price is the
    zone base plus the per-kg rate times the rounded weight, plus the heavy
    surcharge when the rounded weight is over HEAVY_OVER_KG. Raises ValueError
    for an unknown zone, a non-positive weight, or a weight over MAX_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so any invalid parcel raises ValueError
    and the whole call fails. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
