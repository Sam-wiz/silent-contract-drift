"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil, isfinite

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_WEIGHT_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight incurs the heavy surcharge."""
    return weight_kg > HEAVY_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone}")
    if not isfinite(weight_kg) or weight_kg < 0:
        raise ValueError("weight must be a finite non-negative number")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
