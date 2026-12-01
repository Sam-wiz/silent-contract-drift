"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms as a float, e.g. 2500 -> 2.5."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Convert grams to whole kg, rounding up. Returns an int."""
    return -(-grams // 1000)
