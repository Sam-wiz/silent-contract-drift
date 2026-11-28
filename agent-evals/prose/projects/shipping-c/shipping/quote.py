"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    cents = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE
    return cents


def is_heavy(weight_kg: float) -> bool:
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
