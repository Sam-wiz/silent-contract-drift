"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel of this weight incurs the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for the given zone and weight."""
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base_cents, per_kg_cents = RATES[zone]
    price_cents = base_cents + per_kg_cents * ceil(weight_kg)
    if is_heavy(weight_kg):
        price_cents += HEAVY_SURCHARGE_CENTS
    return price_cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of zone and weight pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
