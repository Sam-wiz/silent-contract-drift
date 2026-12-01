"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms as a float (no rounding)."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Convert grams to whole kg, rounding up. Integer math, so no float error."""
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return -(-grams // 1000)
