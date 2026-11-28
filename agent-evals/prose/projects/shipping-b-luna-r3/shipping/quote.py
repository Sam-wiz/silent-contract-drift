"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil, isfinite

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def is_heavy(weight_kg: float) -> bool:
    """Return whether the weight incurs the heavy-parcel surcharge."""
    return weight_kg > HEAVY_SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if not isinstance(weight_kg, (int, float)) or not isfinite(weight_kg) or weight_kg <= 0:
        raise ValueError("weight_kg must be a finite positive number")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping price in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
