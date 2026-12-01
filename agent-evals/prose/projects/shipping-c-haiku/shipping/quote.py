"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError if weight_kg is not a weight the rate card accepts."""
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of weight_kg takes the heavy surcharge.

    Uses the same rounding as quote(): weight is rounded up to a whole kg, and
    the surcharge applies when that is over HEAVY_THRESHOLD_KG. Raises
    ValueError for a weight the rate card does not accept.
    """
    _check_weight(weight_kg)
    return math.ceil(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG get HEAVY_SURCHARGE. Raises ValueError for an unknown
    zone, a non-positive weight, or a parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty list totals 0. Any error
    raised by quote() for a parcel is propagated unchanged.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
