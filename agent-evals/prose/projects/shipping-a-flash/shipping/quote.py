"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    kg = math.ceil(weight_kg)
    if kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg} kg")
    base, per_kg = RATES[zone]
    total = base + per_kg * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge (over 20 kg after rounding up)."""
    return math.ceil(weight_kg) > 20


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total cents for a list of (zone, weight_kg) parcels."""
    return sum(quote(zone, weight) for zone, weight in parcels)
