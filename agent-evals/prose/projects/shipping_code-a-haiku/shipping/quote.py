"""Shipping quotes. Prices come from shipping/rates.py."""
import math

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return it rounded up to whole kg.
    Raises ValueError for non-positive or over-maximum weights."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")
    return math.ceil(weight_kg)


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes the heavy surcharge: its rounded
    weight is over HEAVY_OVER_KG. Validates weight as quote() does."""
    return _billable_kg(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as base + per-kg x
    rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE. Parcels
    over MAX_KG are rejected with ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    kg = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) pairs.
    Each parcel is priced with quote(); an empty list totals 0. Any invalid
    parcel raises ValueError, as quote() does."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
