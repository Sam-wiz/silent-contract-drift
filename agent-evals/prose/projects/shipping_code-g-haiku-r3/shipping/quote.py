"""Shipping quotes. Prices come from shipping/rates.py."""
import math

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the whole kg it is billed at (rounded up).

    Raises ValueError for a non-positive or non-finite weight, or a parcel over MAX_KG.
    """
    if not math.isfinite(weight_kg) or weight_kg <= 0:
        raise ValueError(f"weight must be a positive number of kg: {weight_kg!r}")
    # Thresholds are whole kg, so comparing the rounded weight is the same
    # as comparing the raw weight against them.
    billed_kg = math.ceil(weight_kg)
    if billed_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")
    return billed_kg


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as
    base + per-kg x rounded weight. Parcels over HEAVY_OVER_KG add
    HEAVY_SURCHARGE. Raises ValueError for an unknown zone, a non-positive
    or non-finite weight, or a parcel over MAX_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    The test uses the billed (rounded-up) weight: a parcel is heavy when that
    weight is over HEAVY_OVER_KG. Raises ValueError for the same weights quote() rejects.
    """
    return _billed_kg(weight_kg) > HEAVY_OVER_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty list totals 0. If any parcel is
    invalid, quote() raises ValueError and no total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
