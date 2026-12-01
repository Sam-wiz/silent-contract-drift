"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True if the heavy surcharge applies at this weight (over 20 kg).

    Only the weight is checked; `quote` still rejects parcels over 30 kg.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    rounded = math.ceil(weight_kg)
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total price in cents of (zone, weight_kg) pairs.

    Each parcel is quoted separately; any invalid parcel raises ValueError.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        print(quote(sys.argv[1], float(sys.argv[2])))
    except ValueError as exc:
        sys.exit(f"error: {exc}")
