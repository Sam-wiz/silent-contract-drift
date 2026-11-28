"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Quote in cents. Raises ValueError for unknown zones, non-positive
    weights, or parcels over the weight limit."""
    if zone not in RATES:
        raise ValueError("unknown zone: " + repr(zone))
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError("parcels over " + str(MAX_WEIGHT_KG) + " kg are not accepted")
    base, per_kg = RATES[zone]
    rounded = math.ceil(weight_kg)
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff `quote` adds the heavy surcharge at this weight.

    Compares the actual (unrounded) weight to the threshold, exactly as
    `quote` does. Does not validate the weight.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Total quote in cents over (zone, weight_kg) pairs.

    Each parcel is quoted separately; any invalid parcel raises ValueError.
    An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        print(quote(sys.argv[1], float(sys.argv[2])))
    except ValueError as exc:
        sys.exit("error: " + str(exc))
