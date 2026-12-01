"""Shipping quotes. Prices come from docs/RATES.md, via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless the weight is positive and not over MAX_WEIGHT_KG."""
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive, got {weight_kg}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg}")


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    That is the case when the weight, rounded up to whole kg, is over
    HEAVY_THRESHOLD_KG. Raises ValueError for weights quote() would reject.
    """
    _check_weight(weight_kg)
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` weighing `weight_kg`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG get HEAVY_SURCHARGE_CENTS added. Parcels over
    MAX_WEIGHT_KG are rejected with ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    kg = math.ceil(weight_kg)
    total = base + per_kg * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same validation applies.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
