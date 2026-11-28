"""Helpers."""
import datetime
from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")


def clamp(value: T, lo: T, hi: T) -> T:
    return max(lo, min(hi, value))


def lot_by_id(lots: Iterable, lot_id: str):
    """First lot with the given id, or None."""
    return next((l for l in lots if l.id == lot_id), None)


def expiring_within(lots: Iterable, days: int) -> list:
    """Lots whose ISO expiry falls on or before today + days."""
    cutoff = str(datetime.date.today() + datetime.timedelta(days=days))
    return [l for l in lots if l.expiry <= cutoff]


def partition(items: Iterable[T], pred: Callable[[T], bool]) -> tuple[list[T], list[T]]:
    yes, no = [], []
    for it in items:
        (yes if pred(it) else no).append(it)
    return yes, no
