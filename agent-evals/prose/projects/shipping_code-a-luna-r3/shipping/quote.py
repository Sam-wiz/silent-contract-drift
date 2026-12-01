"""Shipping quotes. Prices come from shipping/rates.py."""
from math import ceil

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    try:
        base, per_kg = RATES[zone]
    except KeyError:
        raise ValueError(f"unknown shipping zone: {zone!r}") from None

    rounded_weight = ceil(weight_kg)
    if rounded_weight > MAX_KG:
        raise ValueError(f"parcel weight exceeds {MAX_KG} kg")

    total = base + per_kg * rounded_weight
    if rounded_weight > HEAVY_OVER_KG:
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping cost in cents for several parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def is_heavy(weight_kg: float) -> bool:
    """Return whether the rate card applies the heavy-parcel surcharge."""
    return ceil(weight_kg) > HEAVY_OVER_KG
