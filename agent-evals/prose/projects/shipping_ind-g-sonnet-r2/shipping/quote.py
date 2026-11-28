"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents."""
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    rounded = math.ceil(weight_kg)
    if rounded > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    base, per_kg = RATES[zone]
    total = base + per_kg * rounded
    if rounded > HEAVY_THRESHOLD_KG:
        total += HEAVY_SURCHARGE
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff `quote` adds the heavy surcharge at this weight.

    Raises ValueError for weights `quote` rejects (non-positive or over the max).
    """
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    rounded = math.ceil(weight_kg)
    if rounded > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted")
    return rounded > HEAVY_THRESHOLD_KG


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total price in cents of (zone, weight_kg) pairs."""
    return sum(quote(zone, weight) for zone, weight in parcels)


if __name__ == "__main__":
    import sys

    from .utils import fmt

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        cents = quote(sys.argv[1], float(sys.argv[2]))
    except ValueError as exc:
        sys.exit(f"error: {exc}")
    print(f"{fmt(cents)} ({cents} cents)")
