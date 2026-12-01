"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

if __package__:
    from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
else:
    from rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether the parcel weight qualifies for the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcel weight exceeds {MAX_WEIGHT_KG} kg")

    base_cents, per_kg_cents = RATES[zone]
    total_cents = base_cents + per_kg_cents * ceil(weight_kg)
    if is_heavy(weight_kg):
        total_cents += HEAVY_SURCHARGE_CENTS
    return total_cents


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Print a shipping quote in cents.")
    parser.add_argument("zone", choices=RATES)
    parser.add_argument("weight_kg", type=float, help="parcel weight in kilograms")
    args = parser.parse_args()

    try:
        total_cents = quote(args.zone, args.weight_kg)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print(total_cents)
