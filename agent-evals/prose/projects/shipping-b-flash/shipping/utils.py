"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format a price in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kilograms, rounding up."""
    return math.ceil(grams / 1000)
