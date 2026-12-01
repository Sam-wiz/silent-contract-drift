"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of `weight_kg` takes HEAVY_SURCHARGE under the rate card.

    Uses the rounded-up weight, so anything over HEAVY_OVER_KG after rounding
    is heavy (15.01 kg is heavy when HEAVY_OVER_KG is 15).
    """
    return math.ceil(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels over HEAVY_OVER_KG get HEAVY_SURCHARGE. Parcels over
    MAX_KG are not accepted and raise ValueError. Unknown zones raise KeyError.
    """
    if zone not in RATES:
        raise KeyError(f"unknown zone: {zone!r}")
    if weight_kg > MAX_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_KG} kg maximum")

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced independently with quote(). If any parcel is invalid,
    the error propagates and no total is returned. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
