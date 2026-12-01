"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil
from collections.abc import Iterable

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_OVER_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def is_heavy(weight_kg: float) -> bool:
    """Return whether rounded parcel weight triggers the heavy surcharge."""
    return ceil(weight_kg) > HEAVY_SURCHARGE_OVER_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if weight_kg < 0:
        raise ValueError("weight cannot be negative")

    rounded_weight = ceil(weight_kg)
    if rounded_weight > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    try:
        base_cents, per_kg_cents = RATES[zone]
    except KeyError:
        raise ValueError(f"unknown shipping zone: {zone!r}") from None

    price = base_cents + per_kg_cents * rounded_weight
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the combined shipping price in cents for a collection of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
