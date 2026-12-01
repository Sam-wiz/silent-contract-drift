"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if a parcel of this weight gets the heavy surcharge."""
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


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total in cents of quoting each (zone, weight_kg) pair.

    Raises ValueError if any parcel is invalid.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import sys

    from .utils import fmt

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        cents = quote(sys.argv[1].upper(), float(sys.argv[2]))
    except ValueError as e:
        sys.exit(f"error: {e}")
    print(f"{cents} cents ({fmt(cents)})")
