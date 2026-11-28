"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding, e.g. 1500 -> 1.5."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up. Returns an int.

    Raises ValueError for negative or NaN input.
    """
    if not grams >= 0:  # also rejects NaN
        raise ValueError(f"grams must be >= 0, got {grams!r}")
    return math.ceil(grams / 1000)
