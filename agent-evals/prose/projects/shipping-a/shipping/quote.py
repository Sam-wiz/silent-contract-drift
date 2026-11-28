"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg not accepted")
    base, per_kg = RATES[zone]
    cents = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE
    return cents


def is_heavy(weight_kg: float) -> bool:
    """True if the parcel is over the heavy threshold and takes the surcharge."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total cents for a list of (zone, weight_kg) parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
