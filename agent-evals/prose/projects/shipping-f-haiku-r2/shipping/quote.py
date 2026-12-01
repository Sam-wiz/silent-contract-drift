"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the same rounding as quote(): the weight is rounded up to a whole kg,
    and the surcharge applies when that is over HEAVY_THRESHOLD_KG. Does not
    check the zone or the maximum weight.
    """
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a sequence of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty sequence totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels whose
    rounded weight is over HEAVY_THRESHOLD_KG get HEAVY_SURCHARGE_CENTS added.
    Raises ValueError for an unknown zone, a non-positive weight, or a parcel
    over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    base, per_kg = RATES[zone]
    total = base + per_kg * billed_kg
    if billed_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total
