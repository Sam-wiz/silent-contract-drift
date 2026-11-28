"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_KG, HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone}")
    if weight_kg <= 0:
        raise ValueError(f"weight must be positive: {weight_kg}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted: {weight_kg}")
    rate = RATES[zone]
    kg = math.ceil(weight_kg)
    total = rate["base"] + rate["per_kg"] * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg):
    """True iff the parcel takes the heavy surcharge under the rate card."""
    return weight_kg > HEAVY_KG


def quote_many(parcels):
    """Total quote in cents for a list of (zone, weight_kg) pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
