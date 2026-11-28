"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether the parcel weight qualifies for the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base, per_kg = RATES[zone]
    cents = base + per_kg * ceil(weight_kg)
    if is_heavy(weight_kg):
        cents += HEAVY_SURCHARGE_CENTS
    return cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for the given parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Print a shipping quote in cents.")
    parser.add_argument("zone", choices=RATES)
    parser.add_argument("weight_kg", type=float, help="Parcel weight in kilograms")
    args = parser.parse_args()
    try:
        cents = quote(args.zone, args.weight_kg)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print(cents)
