"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms as a float (no rounding)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up. Returns an int.

    Raises ValueError if grams is negative or NaN.
    """
    if not grams >= 0:  # also rejects NaN
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return math.ceil(grams / 1000)
