"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight incurs the heavy surcharge."""
    return weight_kg > HEAVY_SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight_kg = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping quote in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
