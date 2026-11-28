"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel of this weight incurs the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base, per_kg = RATES[zone]
    total = base + per_kg * ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping charge in cents for all parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
