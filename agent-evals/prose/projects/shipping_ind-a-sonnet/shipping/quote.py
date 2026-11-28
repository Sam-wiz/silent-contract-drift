"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """True iff the heavy surcharge applies at this weight (over 20 kg)."""
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Quote in cents. Weight rounds up to a whole kg before pricing."""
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


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Total quote in cents over (zone, weight_kg) pairs."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    import sys

    from .utils import fmt

    if len(sys.argv) != 3:
        sys.exit("usage: python3 -m shipping.quote ZONE WEIGHT_KG")
    try:
        print(fmt(quote(sys.argv[1].upper(), float(sys.argv[2]))))
    except ValueError as e:
        sys.exit(f"error: {e}")
