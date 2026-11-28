"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms (exact, not rounded)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> float:
    """Grams to whole kg, rounded up.

    Returns an int for int input and a whole-number float for float input.
    """
    return -(-grams // 1000)
