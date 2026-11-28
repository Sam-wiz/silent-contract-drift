"""Helpers."""
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from typing import TypeVar

T = TypeVar("T")


def clamp(value: T, lo: T, hi: T) -> T:
    return max(lo, min(hi, value))


def partition(items: Iterable[T], pred: Callable[[T], bool]) -> tuple[list[T], list[T]]:
    yes, no = [], []
    for it in items:
        (yes if pred(it) else no).append(it)
    return yes, no


def lot_by_id(lots: Iterable, lot_id: str):
    return next((l for l in lots if l.id == lot_id), None)


def expiring_within(lots: Iterable, days: int, today: date | None = None):
    cutoff = (today or date.today()) + timedelta(days=days)
    return [l for l in lots if date.fromisoformat(l.expiry) <= cutoff]
