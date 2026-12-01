"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import MAX_WEIGHT_KG, RATES, SURCHARGE_CENTS, SURCHARGE_THRESHOLD_KG


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight qualifies for the heavy surcharge."""
    return weight_kg > SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if weight_kg < 0:
        raise ValueError("weight cannot be negative")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight_kg):
        total += SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping cost in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
