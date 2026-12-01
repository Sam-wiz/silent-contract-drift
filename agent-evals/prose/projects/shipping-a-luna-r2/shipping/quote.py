"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_OVER_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone}")
    if weight_kg <= 0 or weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"weight must be greater than 0 and at most {MAX_WEIGHT_KG} kg")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping charge in cents for multiple parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def is_heavy(weight_kg: float) -> bool:
    """Return whether the parcel's weight triggers the heavy surcharge."""
    return weight_kg > HEAVY_SURCHARGE_OVER_KG
