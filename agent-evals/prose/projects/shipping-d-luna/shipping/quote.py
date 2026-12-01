"""Shipping quotes. Prices come from docs/RATES.md."""

import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_SURCHARGE_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether rounded weight incurs the rate card's heavy surcharge."""
    return math.ceil(weight_kg) > HEAVY_SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    rounded_weight = math.ceil(weight_kg)
    if rounded_weight > MAX_WEIGHT_KG:
        raise ValueError("parcel exceeds maximum accepted weight")

    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total quote in cents for a list of zone and weight pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
