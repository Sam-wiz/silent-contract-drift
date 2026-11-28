"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format a price in cents as dollars, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms, without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Grams to whole kg, rounded up (1 g -> 1 kg, 1000 g -> 1 kg, 1001 g -> 2 kg).

    Raises ValueError if grams is negative.
    """
    if grams < 0:
        raise ValueError("grams must not be negative")
    return math.ceil(grams / 1000)
