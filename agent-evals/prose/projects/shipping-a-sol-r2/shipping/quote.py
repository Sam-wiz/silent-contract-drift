"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_SURCHARGE_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether the parcel is eligible for the heavy surcharge."""
    return HEAVY_SURCHARGE_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping charge in cents for a parcel in the given zone."""
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base_cents, per_kg_cents = RATES[zone]
    total_cents = base_cents + per_kg_cents * ceil(weight_kg)
    if is_heavy(weight_kg):
        total_cents += HEAVY_SURCHARGE_CENTS
    return total_cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping charge in cents for the given parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
