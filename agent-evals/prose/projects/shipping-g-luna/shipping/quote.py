"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_WEIGHT_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight incurs the heavy surcharge."""
    return weight_kg > HEAVY_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if weight_kg < 0:
        raise ValueError("weight must not be negative")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"weight over {MAX_WEIGHT_KG} kg is not accepted")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for a collection of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
