"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the chargeable weight: weight rounded up to whole kg.

    Raises ValueError for a non-positive weight or a parcel over MAX_WEIGHT_KG.
    """
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive, got {weight_kg}")

    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_WEIGHT_KG} kg limit")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    Uses the rounded (billed) weight, so 15.5 kg is heavy and 15.0 kg is not.
    Raises ValueError for the same invalid weights as quote().
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG (after rounding) pay the heavy surcharge. Parcels over
    MAX_WEIGHT_KG (after rounding) raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")

    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) parcels.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
