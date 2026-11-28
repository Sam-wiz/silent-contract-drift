"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone code (A, B or C) for a postcode, based on its first digit.

    Unknown or empty prefixes fall back to zone C.
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Human-readable name for a zone code: A -> Metro, B -> Regional, C -> Remote.

    Raises ValueError for an unknown zone code.
    """
    try:
        return ZONE_NAMES[zone]
    except KeyError:
        raise ValueError(f"unknown zone: {zone!r}") from None
