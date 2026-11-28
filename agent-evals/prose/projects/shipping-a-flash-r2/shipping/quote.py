"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import RATES, HEAVY_THRESHOLD_KG, HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted")
    try:
        base, per_kg = RATES[zone]
    except KeyError:
        raise ValueError(f"unknown zone {zone!r}") from None
    cents = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE_CENTS
    return cents


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge (over 20 kg)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total cents for a list of (zone, weight_kg) parcels."""
    return sum(quote(zone, weight) for zone, weight in parcels)
