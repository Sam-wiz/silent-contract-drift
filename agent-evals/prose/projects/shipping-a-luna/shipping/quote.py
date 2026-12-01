"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if weight_kg < 0:
        raise ValueError("weight must not be negative")

    rounded_weight = ceil(weight_kg)
    if rounded_weight > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rate = RATES[zone]
    price = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight
    if rounded_weight > 20:
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's rounded-up weight triggers the surcharge."""
    return ceil(weight_kg) > 20
