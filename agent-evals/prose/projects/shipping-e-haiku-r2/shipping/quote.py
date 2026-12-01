"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless the weight is positive, finite and not over MAX_WEIGHT_KG."""
    if not math.isfinite(weight_kg) or weight_kg <= 0:
        raise ValueError(f"weight must be a positive number of kg, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of `weight_kg` takes the heavy surcharge.

    That is any parcel over HEAVY_THRESHOLD_KG. Validates the weight the same
    way `quote` does, so rejected parcels raise ValueError.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Quote = base + per_kg * ceil(weight_kg), plus HEAVY_SURCHARGE when
    `is_heavy(weight_kg)`. Raises ValueError for an unknown zone,
    a non-positive or non-finite weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    cents = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE
    return cents


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for a collection of (zone, weight_kg) pairs.

    Each parcel is priced with `quote`, so the same rules and errors apply.
    An empty collection totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
