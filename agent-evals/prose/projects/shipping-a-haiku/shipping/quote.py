"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone` of `weight_kg`.

    Raises ValueError for an unknown zone, a non-positive weight, or a weight
    over MAX_WEIGHT_KG. Rounding up to whole kg never crosses the 20 kg or
    30 kg thresholds differently from the raw weight, so the raw weight is
    compared against them.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of `weight_kg` takes the heavy surcharge (over 20 kg).

    Pure threshold check: does not validate the weight against MAX_WEIGHT_KG.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) parcels.

    Each parcel is priced independently with quote(); an empty list totals 0.
    Any invalid parcel raises the same ValueError quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
