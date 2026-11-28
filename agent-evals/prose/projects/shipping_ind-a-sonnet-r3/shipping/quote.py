"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True if `quote` adds the heavy surcharge at this weight."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Raises ValueError for an unknown zone, a non-positive weight, or a
    parcel over the maximum accepted weight.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted")
    base, per_kg = RATES[zone]
    rounded = math.ceil(weight_kg)
    total = base + per_kg * rounded
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents of (zone, weight_kg) parcels.

    Each parcel is priced separately with `quote`; any ValueError from it
    propagates. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    # Usage: python3 -m shipping.quote ZONE WEIGHT_KG
    import argparse

    from .utils import fmt

    parser = argparse.ArgumentParser(description="Print a shipping quote.")
    parser.add_argument("zone", help="zone: A, B or C")
    parser.add_argument("weight_kg", type=float, help="parcel weight in kg")
    args = parser.parse_args()
    try:
        cents = quote(args.zone.upper(), args.weight_kg)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"{fmt(cents)} ({cents} cents)")
