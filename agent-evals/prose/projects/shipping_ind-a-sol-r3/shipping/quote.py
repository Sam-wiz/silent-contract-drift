"""Shipping quotes. Prices come from docs/RATES.md."""

from math import ceil

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return whether a parcel of this weight would incur the heavy surcharge."""
    return HEAVY_THRESHOLD_KG < weight_kg <= MAX_WEIGHT_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping charge in cents for a parcel in the given zone."""
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"Parcels over {MAX_WEIGHT_KG} kg are not accepted")

    base, per_kg = RATES[zone]
    surcharge = HEAVY_SURCHARGE_CENTS if is_heavy(weight_kg) else 0
    return base + per_kg * ceil(weight_kg) + surcharge


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping charge in cents for the parcels."""
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Print a shipping quote in cents.")
    parser.add_argument("zone", choices=RATES)
    parser.add_argument("weight_kg", type=float)
    args = parser.parse_args()
    try:
        cents = quote(args.zone, args.weight_kg)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print(cents)
