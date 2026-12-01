"""Helpers."""

import math


def fmt(cents: int) -> str:
    """Format a cent amount as a dollar string."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert a gram measurement to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to kilograms, rounding up to a whole kilogram."""
    return math.ceil(kg(grams))
