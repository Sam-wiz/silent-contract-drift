"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_WEIGHT_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight incurs the heavy surcharge."""
    return weight_kg > HEAVY_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    try:
        weight = float(weight_kg)
    except (TypeError, ValueError) as exc:
        raise ValueError("weight must be a finite number between 0 and 30 kg") from exc
    if not math.isfinite(weight) or weight < 0 or weight > MAX_WEIGHT_KG:
        raise ValueError("weight must be a finite number between 0 and 30 kg")

    rounded_weight = math.ceil(weight)
    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total quote in cents for a collection of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
