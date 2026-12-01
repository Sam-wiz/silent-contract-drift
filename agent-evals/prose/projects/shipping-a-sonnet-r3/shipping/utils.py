"""Helpers."""


def fmt(cents: int) -> str:
    """Format an amount in cents as a dollar string, e.g. 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms (exact, not rounded)."""
    return grams / 1000


def grams_to_kg_rounded(grams: float) -> int:
    """Grams to whole kg, rounded up (floor-division trick, no float division)."""
    return int(-(-grams // 1000))
