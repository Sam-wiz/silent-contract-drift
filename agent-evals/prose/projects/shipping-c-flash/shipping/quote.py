"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


class QuoteError(ValueError):
    pass


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge under the rate card."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise QuoteError(f"unknown zone: {zone!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise QuoteError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted")
    base, per_kg = RATES[zone]
    kg = math.ceil(weight_kg)
    total = base + per_kg * kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total quote in cents for a list of (zone, weight_kg) parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
