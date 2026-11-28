"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from typing import Iterable

from . import rates


def _billed_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the kg it is billed at (rounded up).

    Raises ValueError for negative weight or a parcel over MAX_KG.
    """
    if weight_kg < 0:
        raise ValueError(f"weight must not be negative: {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > rates.MAX_KG:
        raise ValueError(f"parcel over {rates.MAX_KG} kg is not accepted: {weight_kg!r}")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes the heavy surcharge.

    Uses the same rounding and validation as `quote`, so it raises ValueError
    for any parcel `quote` would reject.
    """
    return _billed_kg(weight_kg) > rates.HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded UP to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE. Parcels
    over MAX_KG are not accepted.
    """
    if zone not in rates.RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = rates.RATES[zone]
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += rates.HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the same rules and errors apply.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
