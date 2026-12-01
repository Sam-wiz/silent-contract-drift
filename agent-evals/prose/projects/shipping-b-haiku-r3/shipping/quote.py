"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Return the whole kg a parcel is priced at, or raise ValueError if it is not accepted."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")

    kg = math.ceil(weight_kg)
    if kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r} kg")
    return kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel takes the heavy surcharge.

    Uses the same rounded weight as `quote`: the surcharge applies when the
    rounded weight is over HEAVY_THRESHOLD_KG. Raises ValueError for the same
    weights `quote` rejects.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. The heavy
    surcharge and the weight limit are applied to that rounded weight.
    Raises ValueError for an unknown zone, a non-positive weight, or a
    parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    kg = _billable_kg(weight_kg)

    rate = RATES[zone]
    price = rate.base + rate.per_kg * kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for a batch of (zone, weight_kg) pairs.

    Each parcel is priced with `quote`. An empty batch totals 0. If any
    parcel is invalid, the ValueError from `quote` propagates and no
    partial total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
