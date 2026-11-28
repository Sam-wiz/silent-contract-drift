"""Shipping quotes. Prices come from docs/RATES.md (see shipping/rates.py)."""
import math

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise TypeError or ValueError unless weight_kg is a weight the card accepts."""
    if not isinstance(weight_kg, (int, float)) or isinstance(weight_kg, bool):
        raise TypeError(f"weight_kg must be a number, got {type(weight_kg).__name__}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg}")


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of weight_kg takes the heavy surcharge.

    A parcel is heavy when its weight is over HEAVY_THRESHOLD_KG (rounding up
    gives the same answer). Raises the same errors as quote() for a weight the
    card does not accept.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg, then priced as
    base + per_kg * rounded_kg, plus HEAVY_SURCHARGE if the parcel is over
    HEAVY_THRESHOLD_KG. Raises ValueError for an unknown zone, a non-positive
    weight, or a parcel over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    # Rounding up first means "over 15 kg" and "rounded over 15 kg" agree:
    # ceil(x) > 15 exactly when x > 15. The same holds for the 30 kg limit.
    kg = math.ceil(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE
    return price


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(); an empty list totals 0. Any error raised
    by quote() for a parcel propagates unchanged.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
