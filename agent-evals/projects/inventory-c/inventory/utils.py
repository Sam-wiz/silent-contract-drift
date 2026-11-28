"""Helpers."""
from typing import Callable, TypeVar

T = TypeVar("T")


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def partition(items: list[T], pred: Callable[[T], bool]) -> tuple[list[T], list[T]]:
    yes: list[T] = []
    no: list[T] = []
    for it in items:
        (yes if pred(it) else no).append(it)
    return yes, no
