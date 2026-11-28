"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding, e.g. 1500 -> 1.5."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up (3000 g -> 3, 3001 g -> 4).

    Returns an int. Raises ValueError for negative grams.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return math.ceil(grams / 1000)
