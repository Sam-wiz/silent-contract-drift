"""Shipping quotes. Prices come from shipping/rates.py."""
import math

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Return the weight rounded UP to whole kg, validating it against the rate card.

    Raises ValueError for a non-positive weight or a parcel over MAX_KG.
    """
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    kg = math.ceil(weight_kg)
    if kg > MAX_KG:
        raise ValueError(f"parcel of {kg} kg exceeds the {MAX_KG} kg maximum")
    return kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge.

    Uses the rounded weight, so it is True iff rounded kg > HEAVY_OVER_KG.
    Raises ValueError for the same invalid weights as quote().
    """
    return _billable_kg(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded UP to the next whole kg first; all limits apply to the
    rounded weight. Price = base + per-kg x rounded weight, plus
    HEAVY_SURCHARGE if the rounded weight is over HEAVY_OVER_KG.

    Raises KeyError for an unknown zone, ValueError for a non-positive weight,
    and ValueError for a parcel over MAX_KG.
    """
    if zone not in RATES:
        raise KeyError(f"unknown zone: {zone!r}")
    kg = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * kg
    if kg > HEAVY_OVER_KG:
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels) -> int:
    """Return the total shipping price in cents for an iterable of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and errors apply.
    An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
