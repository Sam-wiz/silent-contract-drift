"""Shipping quotes. Prices come from shipping/rates.py."""

from math import ceil

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether rounded billable weight triggers the heavy surcharge."""
    return ceil(weight_kg) > HEAVY_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    base, per_kg = RATES[zone]
    billable_kg = ceil(weight_kg)
    if billable_kg > MAX_KG:
        raise ValueError(f"parcel exceeds maximum weight of {MAX_KG} kg")

    total = base + per_kg * billable_kg
    if billable_kg > HEAVY_OVER_KG:
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping charge in cents for all parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
