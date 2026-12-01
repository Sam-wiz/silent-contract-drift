"""Shipping quotes. Prices come from shipping/rates.py."""
from math import ceil

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Return the chargeable weight: weight rounded up to whole kg.

    Raises ValueError for non-positive weights and parcels over MAX_KG.
    """
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    billed_kg = ceil(weight_kg)
    if billed_kg > MAX_KG:
        raise ValueError(f"parcel of {weight_kg} kg exceeds the {MAX_KG} kg limit")
    return billed_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    Uses the rounded-up weight, so a parcel is heavy when its billed kg is over
    HEAVY_OVER_KG. Raises ValueError for the same weights `quote` rejects.
    """
    return _billed_kg(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels whose rounded weight is over HEAVY_OVER_KG add
    HEAVY_SURCHARGE. Raises ValueError for unknown zones, non-positive weights,
    and parcels over MAX_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    cents = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE
    return cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the same rules and errors apply. An
    empty list totals 0. If any parcel is invalid, the error propagates and no
    total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
