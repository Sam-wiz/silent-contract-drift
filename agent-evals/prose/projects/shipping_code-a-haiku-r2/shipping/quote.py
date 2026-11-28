"""Shipping quotes. Prices come from shipping/rates.py."""
import math
from collections.abc import Iterable

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def _billable_kg(weight_kg: float) -> int:
    """Whole kg a parcel is priced at. Raises ValueError for invalid or over-max weights."""
    if not math.isfinite(weight_kg) or weight_kg < 0:
        raise ValueError(f"invalid weight: {weight_kg!r}")
    billable = math.ceil(weight_kg)
    if billable > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")
    return billable


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Quote = base +
    per-kg x rounded weight, plus HEAVY_SURCHARGE when the rounded weight is
    over HEAVY_OVER_KG. Parcels over MAX_KG raise ValueError, as do unknown
    zones and negative or non-finite weights.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    billable = _billable_kg(weight_kg)
    base, per_kg = RATES[zone]
    price = base + per_kg * billable
    if billable > HEAVY_OVER_KG:
        price += HEAVY_SURCHARGE
    return price


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of this weight takes HEAVY_SURCHARGE under the rate card.

    Uses the same rounding and validation as quote(), so it raises ValueError
    for the same invalid or over-max weights.
    """
    return _billable_kg(weight_kg) > HEAVY_OVER_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for (zone, weight_kg) pairs.

    Each parcel is priced with quote(), so the same rules and ValueError cases
    apply. An empty iterable totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
