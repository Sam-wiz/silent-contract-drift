"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel's weight triggers the heavy surcharge."""
    return weight_kg > HEAVY_SURCHARGE_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return a shipping quote in cents for a zone and parcel weight."""
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if not isinstance(weight_kg, (int, float)) or not math.isfinite(weight_kg):
        raise ValueError("weight_kg must be a finite, non-negative number")
    if weight_kg < 0:
        raise ValueError("weight_kg must be a finite, non-negative number")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight = math.ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base"] + rate["per_kg"] * rounded_weight
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total quote in cents for a list of zone and weight pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
