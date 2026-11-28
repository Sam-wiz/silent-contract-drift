"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms (exact, no rounding)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kg, rounding up (e.g. 1 g -> 1 kg, 1000 g -> 1 kg, 1001 g -> 2 kg).

    Raises ValueError for negative input.
    """
    if not grams >= 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return math.ceil(grams / 1000)
