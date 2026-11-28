"""Shipping quotes. Prices come from docs/RATES.md (via shipping/rates.py)."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG add HEAVY_SURCHARGE_CENTS. Raises ValueError for an
    unknown zone, a non-positive or non-finite weight, or a weight over
    MAX_WEIGHT_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not math.isfinite(weight_kg) or weight_kg <= 0:
        raise ValueError(f"weight must be a positive number of kg: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = base + per_kg * billed_kg
    if weight_kg > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff a parcel of `weight_kg` takes the heavy surcharge.

    The rule is strictly over HEAVY_THRESHOLD_KG on the raw weight, so exactly
    20 kg is not heavy. This is a plain predicate: it does not validate the
    weight, and it does not check the MAX_WEIGHT_KG limit.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for several parcels.

    Each `(zone, weight_kg)` pair is priced with `quote()` and the results are
    summed. An empty iterable gives 0. Any invalid parcel raises the same
    ValueError as `quote()`.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
