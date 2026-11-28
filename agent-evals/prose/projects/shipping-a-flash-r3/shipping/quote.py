"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import RATES, MAX_KG, HEAVY_KG, HEAVY_SURCHARGE


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_KG:
        raise ValueError("parcel over 30 kg is not accepted")
    kg = math.ceil(weight_kg)
    base, per_kg = RATES[zone]
    total = base + per_kg * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge (> 20 kg after rounding up)."""
    return math.ceil(weight_kg) > HEAVY_KG


def quote_many(parcels: list) -> int:
    """Total cents for a list of (zone, weight_kg) pairs."""
    return sum(quote(zone, weight) for zone, weight in parcels)
