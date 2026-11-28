"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of this weight takes the heavy surcharge (over 20 kg).

    This is a pure predicate: it does not reject parcels over MAX_WEIGHT_KG.
    """
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg before pricing. Parcels over
    HEAVY_THRESHOLD_KG get HEAVY_SURCHARGE_CENTS added. Parcels over
    MAX_WEIGHT_KG, unknown zones and non-positive weights raise ValueError.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcel over {MAX_WEIGHT_KG} kg is not accepted: {weight_kg!r}")

    billable_kg = math.ceil(weight_kg)
    rate = RATES[zone]
    price = rate["base"] + rate["per_kg"] * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total price in cents for a list of (zone, weight_kg) parcels.

    Each parcel is priced independently with quote(), so the heavy surcharge
    applies per parcel. An empty list totals 0. Any invalid parcel raises the
    same ValueError that quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
