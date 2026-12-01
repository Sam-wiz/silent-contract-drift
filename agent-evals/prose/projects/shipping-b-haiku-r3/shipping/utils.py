"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> '$12.34'."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms, without rounding."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> float:
    """Convert grams to whole kg, rounding up. 1000 -> 1, 1001 -> 2, 0 -> 0.

    Raises ValueError if `grams` is negative.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return -(-grams // 1000)
