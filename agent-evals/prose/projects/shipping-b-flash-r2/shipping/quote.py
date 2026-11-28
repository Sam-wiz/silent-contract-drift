"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_KG, HEAVY_SURCHARGE_CENTS, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    kg = math.ceil(weight_kg)
    if kg > MAX_KG:
        raise ValueError(f"parcels over {MAX_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    return base + per_kg * kg + (HEAVY_SURCHARGE_CENTS if kg > HEAVY_KG else 0)


def is_heavy(weight_kg: float) -> bool:
    return math.ceil(weight_kg) > HEAVY_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
