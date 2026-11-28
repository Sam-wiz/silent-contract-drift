"""Helpers."""

from math import ceil


def fmt(cents: int) -> str:
    """Format an integer number of cents as a dollar amount."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to kilograms and round up to a whole kilogram."""
    return ceil(kg(grams))
