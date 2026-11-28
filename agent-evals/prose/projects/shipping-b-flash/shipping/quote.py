"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    base, per_kg = RATES[zone]
    kg = math.ceil(weight_kg)
    if kg > MAX_KG:
        raise ValueError(f"parcels over {MAX_KG} kg are not accepted")
    return base + per_kg * kg + (HEAVY_SURCHARGE_CENTS if is_heavy(weight_kg) else 0)


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total quote in cents for a list of (zone, weight_kg) parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel's rounded weight exceeds 20 kg and takes the surcharge."""
    return math.ceil(weight_kg) > 20
