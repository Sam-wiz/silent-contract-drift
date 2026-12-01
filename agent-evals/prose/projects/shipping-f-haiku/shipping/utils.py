"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms, without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to kg, rounded up to the next whole kg.

    Raises ValueError if `grams` is negative.
    """
    if grams < 0:
        raise ValueError(f"grams must not be negative: {grams}")
    return math.ceil(grams / 1000)
