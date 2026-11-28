"""Shipping quotes. Prices come from docs/RATES.md."""

import math

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE_CENTS, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone}")
    base, per_kg = RATES[zone]
    if weight_kg > MAX_KG:
        raise ValueError("parcel over 30 kg is not accepted")
    rounded = math.ceil(weight_kg)
    cents = base + per_kg * rounded
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE_CENTS
    return cents


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge under the rate card."""
    return weight_kg > HEAVY_OVER_KG


def quote_many(parcels: list) -> int:
    """Total cents for a list of (zone, weight_kg) pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
