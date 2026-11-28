"""Helpers."""


def clamp_pct(pct: int) -> int:
    """Clamp a rollout percentage to the inclusive range 0-100."""
    return max(0, min(100, int(pct)))


def flag_names(registry: dict) -> list[str]:
    """Sorted flag names in a registry."""
    return sorted(registry)
