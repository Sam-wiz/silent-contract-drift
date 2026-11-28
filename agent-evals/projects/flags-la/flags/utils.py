"""Helpers."""


def clamp_pct(pct: int) -> int:
    """Coerce a rollout percentage into the 0-100 range."""
    return max(0, min(100, int(pct)))


def flag_names(registry: dict) -> list[str]:
    """Return a registry's flag names in sorted order."""
    return sorted(registry)
