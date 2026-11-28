"""Helpers."""
import math


def fmt(cents: int) -> str:
    """Format an integer number of cents as a dollar amount."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kilograms, rounding partial kilograms up."""
    return math.ceil(kg(grams))
