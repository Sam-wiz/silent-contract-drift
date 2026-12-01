"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

if __package__:
    from . import rates
else:
    import rates


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel of this weight qualifies for the surcharge."""
    return rates.HEAVY_THRESHOLD_KG < weight_kg <= rates.MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > rates.MAX_WEIGHT_KG:
        raise ValueError(f"Parcel exceeds the {rates.MAX_WEIGHT_KG} kg weight limit")

    base, per_kg = rates.RATES[zone]
    total = base + per_kg * ceil(weight_kg)
    if is_heavy(weight_kg):
        total += rates.HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the combined shipping price in cents for the given parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Print a shipping quote in cents.")
    parser.add_argument("zone", choices=tuple(rates.RATES))
    parser.add_argument("weight_kg", type=float)
    args = parser.parse_args()
    try:
        total = quote(args.zone, args.weight_kg)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print(total)
