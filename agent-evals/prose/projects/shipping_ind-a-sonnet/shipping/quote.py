"""Shipping quotes. Prices come from docs/RATES.md."""
import math
import sys
from collections.abc import Iterable

from .utils import fmt
from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True iff `quote` adds the heavy surcharge at this weight.

    The test is on the actual weight: exactly 20 kg is not heavy, 20.5 kg is.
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
    # Surcharge applies on the actual weight being over 20 kg (20.5 kg rounds
    # to 21 kg, and is over; exactly 20 kg is not).
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE
    return total


def quote_many(parcels: Iterable[tuple[str, float]]) -> int:
    """Return the total price in cents of `(zone, weight_kg)` pairs.

    Each parcel is quoted separately; any invalid parcel raises ValueError.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


def _main(argv: list[str]) -> int:
    """CLI: `python3 -m shipping.quote ZONE WEIGHT_KG`; prints the quote."""
    if len(argv) != 2:
        print("usage: python3 -m shipping.quote ZONE WEIGHT_KG", file=sys.stderr)
        return 2
    try:
        cents = quote(argv[0].upper(), float(argv[1]))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"{fmt(cents)} ({cents} cents)")
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
