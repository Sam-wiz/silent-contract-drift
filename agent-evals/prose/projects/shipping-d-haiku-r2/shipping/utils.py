"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding, e.g. 1500 -> 1.5."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up. 0 g -> 0 kg, 1 g -> 1 kg, 1000 g -> 1 kg.

    Whole-gram inputs use integer arithmetic, so there is no float error.
    Raises ValueError for negative grams.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    if isinstance(grams, int):
        return -(-grams // 1000)
    return math.ceil(grams / 1000)
