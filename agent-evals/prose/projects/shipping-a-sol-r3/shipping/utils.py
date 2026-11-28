"""Helpers."""

from math import ceil


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: int | float) -> float:
    """Convert grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: int | float) -> int:
    """Convert grams to kilograms and round up to a whole kilogram."""
    return ceil(kg(grams))
