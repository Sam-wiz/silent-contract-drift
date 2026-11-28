"""Helpers."""

import math


def fmt(cents: int) -> str:
    """Format an integer cent amount as a dollar value."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Convert grams to whole kilograms, rounding up."""
    return math.ceil(grams / 1000)
