"""Shipping quotes. Prices come from docs/RATES.md, via shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _billed_kg(weight_kg: float) -> int:
    """Validate a parcel weight and return the billed (rounded-up) kg.

    Raises ValueError for non-positive weights and for weights over 30 kg.
    """
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")
    return math.ceil(weight_kg)


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes the heavy surcharge.

    That is when the billed (rounded-up) weight is over 15 kg. Raises
    ValueError for the same invalid weights that quote() rejects.
    """
    return _billed_kg(weight_kg) > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg. Parcels over 15 kg add a
    500-cent surcharge. Parcels over 30 kg are rejected with ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billed_kg = _billed_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billed_kg
    if billed_kg > HEAVY_THRESHOLD_KG:
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for (zone, weight_kg) pairs.

    Each parcel is priced independently with quote(), so the rounding and
    heavy surcharge apply per parcel. An empty iterable totals 0. Any invalid
    parcel raises the same ValueError that quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
