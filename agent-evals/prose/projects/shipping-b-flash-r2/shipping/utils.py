"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format a cents amount as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: int) -> float:
    """Convert grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Convert grams to kilograms, rounding up to the next whole kg."""
    return math.ceil(grams / 1000)
