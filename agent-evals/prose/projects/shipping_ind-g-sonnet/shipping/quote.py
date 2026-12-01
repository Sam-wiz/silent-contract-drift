"""Shipping quotes. Prices come from docs/RATES.md."""
import math
from collections.abc import Iterable

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Raises ValueError for unknown zones, non-positive weights, or parcels
    over the maximum weight.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive: {weight_kg!r}")
    # Limit and surcharge apply to the actual weight (over 30 kg / over 15 kg).
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg not accepted: {weight_kg!r}")
    base, per_kg = RATES[zone]
    total = base + per_kg * math.ceil(weight_kg)
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def is_heavy(weight_kg: float) -> bool:
    """True iff ``quote`` adds the heavy surcharge at this weight.

    That is, the actual (unrounded) weight is over the heavy threshold and
    still within the accepted maximum. Weights over the maximum are rejected
    by ``quote`` rather than surcharged, so they return False.
    """
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents of ``(zone, weight_kg)`` parcels.

    Each parcel is priced with ``quote``, so any invalid parcel raises
    ValueError. An empty list totals 0.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import argparse

    from .utils import fmt

    parser = argparse.ArgumentParser(
        prog="python3 -m shipping.quote", description="Print a shipping quote."
    )
    parser.add_argument("zone", help="zone letter (A, B or C)")
    parser.add_argument("weight_kg", type=float, help="parcel weight in kg")
    args = parser.parse_args()
    try:
        cents = quote(args.zone, args.weight_kg)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"{fmt(cents)} ({cents} cents)")
