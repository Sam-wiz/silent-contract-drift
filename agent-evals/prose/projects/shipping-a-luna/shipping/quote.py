"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_THRESHOLD_KG,
    RATES,
    WEIGHT_LIMIT_KG,
)


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight triggers the heavy surcharge."""
    return weight_kg > HEAVY_SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone}")
    if weight_kg < 0:
        raise ValueError("weight must not be negative")
    if weight_kg > WEIGHT_LIMIT_KG:
        raise ValueError(f"parcels over {WEIGHT_LIMIT_KG} kg are not accepted")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for multiple parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
