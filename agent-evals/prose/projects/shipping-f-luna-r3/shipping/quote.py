"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_SURCHARGE_OVER_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight triggers the heavy surcharge."""
    return weight_kg > HEAVY_SURCHARGE_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg < 0:
        raise ValueError("weight must be non-negative")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError("parcels over 30 kg are not accepted")
    try:
        rate = RATES[zone]
    except KeyError:
        raise ValueError(f"unknown shipping zone: {zone}") from None

    rounded_weight = ceil(weight_kg)
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
