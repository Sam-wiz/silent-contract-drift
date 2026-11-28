"""Helpers."""
from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")


def clamp(value: T, lo: T, hi: T) -> T:
    return max(lo, min(hi, value))


def partition(items: Iterable[T], pred: Callable[[T], bool]) -> tuple[list[T], list[T]]:
    yes, no = [], []
    for it in items:
        (yes if pred(it) else no).append(it)
    return yes, no
