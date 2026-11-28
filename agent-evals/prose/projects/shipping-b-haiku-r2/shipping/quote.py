"""Shipping quotes. Prices come from docs/RATES.md (via shipping/rates.py)."""
import math

from .rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    """Return the shipping price in cents.

    Weight is rounded up to the next whole kg. Parcels over HEAVY_THRESHOLD_KG
    add HEAVY_SURCHARGE_CENTS. Raises ValueError for an unknown zone, a
    non-positive weight, or a parcel over MAX_KG.
    """
    if zone not in RATES:
        raise ValueError(f"unknown zone: {zone!r}")
    if not weight_kg > 0:
        raise ValueError(f"weight must be positive, got {weight_kg!r}")
    if weight_kg > MAX_KG:
        raise ValueError(f"parcel over {MAX_KG} kg is not accepted: {weight_kg!r}")

    base, per_kg = RATES[zone]
    billable_kg = math.ceil(weight_kg)
    price = base + per_kg * billable_kg
    if is_heavy(weight_kg):
        price += HEAVY_SURCHARGE_CENTS
    return price


def is_heavy(weight_kg: float) -> bool:
    """Return True iff a parcel of weight_kg takes the heavy surcharge (strictly over 20 kg).

    This is a pure threshold check: it does not validate the weight range, so
    use quote() to reject non-positive or over-30 kg parcels.
    """
    # Rounding up preserves the threshold: ceil(w) > N iff w > N, so raw weight is compared.
    return weight_kg > HEAVY_THRESHOLD_KG


def quote_many(parcels: list[tuple[str, float]]) -> int:
    """Return the total shipping price in cents for a list of (zone, weight_kg) pairs.

    Each parcel is priced by quote(). An empty list totals 0. Any invalid parcel
    raises the same ValueError that quote() would.
    """
    return sum(quote(zone, weight_kg) for zone, weight_kg in parcels)
