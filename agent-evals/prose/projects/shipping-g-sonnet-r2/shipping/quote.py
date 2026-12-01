"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True iff the parcel takes the heavy surcharge.

    The surcharge applies to the actual weight, strictly over the threshold
    (so exactly 15 kg is not heavy, and 15.1 kg is, even though it prices as
    16 kg). Does not validate the weight or the 30 kg limit; see quote().
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to a whole kg first; the heavy surcharge and the
    weight limit apply to the actual weight (over 15 kg / over 30 kg).
    Raises ValueError for unknown zones, non-positive weights, or parcels
    over the limit.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    total = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents for (zone, weight_kg) pairs.

    Each parcel is priced independently with quote(), so the rate card's
    rounding, heavy surcharge and limits apply per parcel. An invalid parcel
    raises ValueError; an empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
