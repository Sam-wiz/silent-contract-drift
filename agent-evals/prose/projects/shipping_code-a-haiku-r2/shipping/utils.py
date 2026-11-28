"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms as a float (no rounding)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up. Raises ValueError for negative or non-finite input."""
    if not math.isfinite(grams) or grams < 0:
        raise ValueError(f"invalid grams: {grams!r}")
    return math.ceil(grams / 1000)
