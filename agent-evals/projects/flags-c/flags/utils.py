"""Helpers."""


def clamp_pct(pct: int) -> int:
    return max(0, min(100, int(pct)))


def flag_names(registry: dict) -> list[str]:
    return sorted(registry)
