"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: int) -> float:
    """Convert a weight in grams to kilograms."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Round a weight in grams up to whole kilograms."""
    return (grams + 999) // 1000
