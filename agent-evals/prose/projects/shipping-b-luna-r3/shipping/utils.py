"""Helpers."""

from math import ceil


def fmt(cents: int) -> str:
    """Format a cent amount as a dollar value."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: int | float) -> float:
    """Convert grams to kilograms without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: int | float) -> int:
    """Convert grams to kilograms, rounding up to the next whole kg."""
    return ceil(grams / 1000)
