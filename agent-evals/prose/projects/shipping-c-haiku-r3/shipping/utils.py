"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding, e.g. 1500 -> 1.5."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up (1 g -> 1 kg, 1000 g -> 1 kg, 1001 g -> 2 kg).

    Raises ValueError for negative input.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return math.ceil(grams / 1000)
