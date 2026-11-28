"""Shipping quotes. Prices come from shipping/rates.py."""
from math import ceil

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight triggers the heavy surcharge."""
    return weight_kg > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_KG:
        raise ValueError(f"weight exceeds maximum of {MAX_KG} kg")

    base, per_kg = RATES[zone]
    rounded_weight = ceil(weight_kg)
    total = base + per_kg * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping price in cents for all parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
