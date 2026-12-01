"""Shipping quotes. Prices come from shipping/rates.py."""

from math import ceil

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's rounded weight triggers the heavy surcharge."""
    return ceil(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    rounded_weight = ceil(weight_kg)
    if rounded_weight > MAX_KG:
        raise ValueError("parcel exceeds maximum weight")

    base, per_kg = RATES[zone]
    total = base + per_kg * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
