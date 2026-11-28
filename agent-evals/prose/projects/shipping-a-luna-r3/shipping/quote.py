"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import (
    HEAVY_SURCHARGE_CENTS,
    HEAVY_SURCHARGE_THRESHOLD_KG,
    MAX_WEIGHT_KG,
    RATES,
)


def quote(zone: str, weight_kg: float) -> int:
    if zone not in RATES:
        raise ValueError(f"unknown shipping zone: {zone!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")

    rounded_weight_kg = ceil(weight_kg)
    rate = RATES[zone]
    total = rate["base_cents"] + rate["per_kg_cents"] * rounded_weight_kg
    if weight_kg > HEAVY_SURCHARGE_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total
