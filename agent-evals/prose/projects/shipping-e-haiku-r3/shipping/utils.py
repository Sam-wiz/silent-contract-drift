"""Helpers."""


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string: 1234 -> "$12.34"."""
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams: float) -> float:
    """Convert grams to kilograms (exact division by 1000, no rounding)."""
    return grams / 1000


def grams_to_kg_rounded(grams: int) -> int:
    """Grams to whole kg, rounded up: 1 g -> 1 kg, 1000 g -> 1 kg, 1001 g -> 2 kg.

    Raises ValueError for negative input.
    """
    if grams < 0:
        raise ValueError(f"grams must be non-negative, got {grams!r}")
    return -(-grams // 1000)
