"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms as a float, without rounding (1500 g -> 1.5)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up (0 g -> 0 kg, 1 g -> 1 kg, 1000 g -> 1 kg).

    Raises ValueError for negative weights.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return math.ceil(grams / 1000)
