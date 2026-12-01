"""Shipping quotes. Prices come from docs/RATES.md, via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Parcels over HEAVY_THRESHOLD_KG
    add HEAVY_SURCHARGE_CENTS. Raises ValueError for an unknown zone, a
    non-positive weight, or a weight over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"weight {weight_kg} kg exceeds {MAX_WEIGHT_KG} kg limit")

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight takes the heavy surcharge (over HEAVY_THRESHOLD_KG).

    Only the weight is checked, so this does not reject parcels over MAX_WEIGHT_KG;
    quote() does that.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(). An empty list totals 0. Any invalid
    parcel raises the same ValueError quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
