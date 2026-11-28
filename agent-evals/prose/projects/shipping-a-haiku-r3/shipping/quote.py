"""Shipping quotes. Prices come from docs/RATES.md via shipping/rates.py."""
import math
from typing import Iterable, Tuple

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES


def _check_weight(weight_kg: float) -> None:
    """Raise ValueError unless weight_kg is an accepted parcel weight (0 < w <= 30)."""
    if not weight_kg > 0:  # also rejects NaN
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_WEIGHT_KG:
        raise ValueError(f"parcels over {MAX_WEIGHT_KG} kg are not accepted, got {weight_kg!r}")


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of this weight takes the heavy surcharge (over 20 kg).

    Raises ValueError for weights that quote() would reject.
    """
    _check_weight(weight_kg)
    return weight_kg > HEAVY_THRESHOLD_KG


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents for a parcel in `zone`.

    Weight is rounded up to the next whole kg for pricing. The heavy surcharge
    and the weight limit are checked against the actual weight; because the
    rounded weight is never below the actual weight and never crosses a whole
    kg boundary at 20 or 30, the result is the same either way.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    _check_weight(weight_kg)

    rate = RATES[zone]
    billed_kg = math.ceil(weight_kg)
    total = rate["base_cents"] + rate["per_kg_cents"] * billed_kg
    if is_heavy(weight_kg):
        total += HEAVY_SURCHARGE_CENTS
    return total


def quote_many(parcels: Iterable[Tuple[str, float]]) -> int:
    """Return the total price in cents for a collection of (zone, weight_kg) parcels.

    Each parcel is priced independently with quote(), so the heavy surcharge
    applies per parcel. An empty collection totals 0. If any parcel is invalid,
    ValueError is raised and no partial total is returned.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
