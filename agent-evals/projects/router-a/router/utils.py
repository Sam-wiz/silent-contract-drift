"""Small helpers for the router."""
from collections.abc import Iterable
from typing import TypeVar

from .models import Parcel, Vehicle

T = TypeVar("T", Parcel, Vehicle)


def total_weight(parcels: Iterable[Parcel]) -> float:
    return sum(p.weight_kg for p in parcels)


def by_id(items: Iterable[T]) -> dict[str, T]:
    return {i.id: i for i in items}
