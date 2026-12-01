"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the billed weight: `weight_kg` rounded up to whole kg.

    Raises ValueError for a non-positive weight or a parcel over MAX_WEIGHT_KG.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")
    return billed_kg


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` weighing `weight_kg`.

    Weight is rounded up to the next whole kg. Price = base + per_kg * rounded
    weight, plus the heavy surcharge for parcels over HEAVY_THRESHOLD_KG.
    Raises ValueError for an unknown zone, a non-positive weight, or a parcel
    over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    That is the case when the rounded-up weight is over HEAVY_THRESHOLD_KG. Applies the
    same weight validation as `quote`, so it raises ValueError for a non-positive
    weight or a parcel over MAX_WEIGHT_KG.
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the same rules and errors apply; an invalid
    parcel raises ValueError and no total is returned. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
