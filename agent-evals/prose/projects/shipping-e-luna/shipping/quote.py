"""Shipping quotes. Prices come from docs/RATES.md."""

import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_WEIGHT_KG, RATES, WEIGHT_LIMIT_KG


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel exceeds the rate card heavy threshold."""
    return weight_kg > HEAVY_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if not isinstance(weight_kg, (int, float)) or not math.isfinite(weight_kg) or weight_kg < 0:
        raise ValueError("weight_kg must be a finite, non-negative number")
    if weight_kg > WEIGHT_LIMIT_KG:
        raise ValueError(f"parcels over {WEIGHT_LIMIT_KG} kg are not accepted")

    rounded_weight = math.ceil(weight_kg)
    base_cents, per_kg_cents = RATES[zone]
    total = base_cents + per_kg_cents * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping price in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
