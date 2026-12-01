"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether the weight qualifies for the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base_cents, cents_per_kg = RATES[zone]
    total_cents = base_cents + cents_per_kg * ceil(weight_kg)
    if is_heavy(weight_kg):
        total_cents += HEAVY_SURCHARGE_CENTS
    return total_cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for the parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
