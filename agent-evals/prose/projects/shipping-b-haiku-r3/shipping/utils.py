"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer amount of cents as dollars, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms (1000 g -> 1.0 kg). No rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up (1 g -> 1 kg, 1000 g -> 1 kg, 1001 g -> 2 kg).

    Raises ValueError for negative grams.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative: {grams!r}")
    return math.ceil(grams / 1000)
