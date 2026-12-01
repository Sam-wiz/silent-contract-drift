"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if `quote` adds the heavy surcharge at this weight."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
    if zone not in RATES:
        raise ValueError("unknown zone: " + repr(zone))
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError("parcels over %d kg are not accepted" % MAX_WEIGHT_KG)
    base, per_kg = RATES[zone]
    total = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total price in cents of (zone, weight_kg) pairs.

    An empty list totals 0. Any invalid parcel raises ValueError, as in quote.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        print(quote(sys.argv[1].upper(), float(sys.argv[2])))
    except ValueError as exc:
        sys.exit("error: " + str(exc))
