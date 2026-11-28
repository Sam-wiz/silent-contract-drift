"""Helpers."""

from math import ceil

from math import ceil


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to kilograms, rounding up to the next whole kilogram."""
    return ceil(grams / 1000)
