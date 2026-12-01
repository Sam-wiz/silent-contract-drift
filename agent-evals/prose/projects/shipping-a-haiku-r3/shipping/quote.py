"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Price is base + per-kg * kg,
    plus a heavy surcharge for parcels over HEAVY_THRESHOLD_KG.
    Raises ValueError for an unknown zone or a weight that is not positive
    or is over MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    kg = math.ceil(weight_kg)
    total = base + per_kg * kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """True if a parcel of this weight takes the heavy surcharge (over 20 kg)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced with quote(); any invalid parcel raises ValueError.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
