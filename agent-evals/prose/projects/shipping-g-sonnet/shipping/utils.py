"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms, without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Whole kg, rounded up (integer math, so no float error)."""
    return -(-grams // 1000)
