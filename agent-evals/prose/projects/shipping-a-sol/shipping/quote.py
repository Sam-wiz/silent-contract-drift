"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether the parcel is eligible for the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcels over {MAX_WEIGHT_KG} kg are not accepted")

    base, per_kg = RATES[zone]
    total = base + per_kg * ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the sum of the individual parcel quotes in cents."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
