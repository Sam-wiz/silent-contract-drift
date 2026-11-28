"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from typing import Iterable, Tuple

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless 0 < weight_kg <= MAX_WEIGHT_KG (rejects NaN too)."""
    if not (0 < weight_kg <= MAX_WEIGHT_KG):
        raise ValueError(f"weight must be > 0 and <= {MAX_WEIGHT_KG} kg, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of this weight takes the heavy surcharge.

    That is, the weight is strictly over HEAVY_THRESHOLD_KG. Raises ValueError
    for weights that quote() would reject.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Quote = base + per-kg * billed kg,
    plus HEAVY_SURCHARGE_CENTS for parcels over HEAVY_THRESHOLD_KG.

    Raises ValueError for an unknown zone, a non-positive or NaN weight, or a
    weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total in cents for a collection of (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so rounding and surcharges apply per
    parcel. An empty collection totals 0. Any invalid parcel raises ValueError.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
