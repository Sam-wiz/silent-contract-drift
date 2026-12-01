"""Helpers."""

from math import ceil


def fmt(cents: int) -> str:
    """Format a cent amount as a dollar string with two decimal places."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding to a whole kilogram."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to kilograms, rounding up to a whole kilogram."""
    return ceil(kg(grams))
