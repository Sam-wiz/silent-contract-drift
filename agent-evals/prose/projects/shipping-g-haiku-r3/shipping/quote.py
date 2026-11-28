"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return its billable weight (rounded up to whole kg).

    Raises ValueError for a non-positive weight or a weight over MAX_WEIGHT_KG.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    billable_kg = math.ceil(weight_kg)
    if billable_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")
    return billable_kg


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over HEAVY_THRESHOLD_KG
    pay the heavy surcharge. Raises ValueError for an unknown zone, a
    non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * billable_kg
    if billable_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` pays the heavy surcharge.

    Uses the same weight validation as `quote()`, so it raises ValueError for
    the same weights `quote()` rejects.
    """
    return _billable_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote_many(parcels) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with `quote()`, so the same validation applies and an
    invalid parcel raises ValueError. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
