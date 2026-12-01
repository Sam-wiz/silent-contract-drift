"""Shipping quotes. Prices come from shipping/rates.py."""
import math

from . import rates


def _billable_kg(weight_kg: float) -> int:
    """Return the weight in whole kg that pricing uses. Raises ValueError if not accepted."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    billable_kg = math.ceil(weight_kg)
    if billable_kg > rates.MAX_KG:
        raise ValueError(f"parcel over {rates.MAX_KG} kg is not accepted: {weight_kg!r}")
    return billable_kg


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of ``weight_kg`` takes the heavy surcharge.

    Uses the same rounding and limits as ``quote``, so it raises ValueError
    for a non-positive weight or a weight over ``rates.MAX_KG``.
    """
    return _billable_kg(weight_kg) > rates.HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel of ``weight_kg`` in ``zone``.

    Weight is rounded up to the next whole kg before pricing. The price is the
    zone's base plus its per-kg rate times the rounded weight, plus
    ``rates.HEAVY_SURCHARGE`` when the rounded weight is over ``rates.HEAVY_OVER_KG``.
    Raises ValueError for an unknown zone, a non-positive weight, or a weight
    over ``rates.MAX_KG``.
    """
    if zone not in rates.RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable_kg = _billable_kg(weight_kg)

    base, per_kg = rates.RATES[zone]
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += rates.HEAVY_SURCHARGE
    return price


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with ``quote``, so the same rules and errors apply.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
