"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}

ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone code for a postcode, based on its first digit.

    Prefixes 1-2 map to A, 3-4 to B. Any other prefix (including 5 and
    non-digit or empty input) falls back to C.
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the display name for a zone code: A -> Metro, B -> Regional, C -> Remote.

    Raises ValueError for any other zone code.
    """
    if zone not in ZONE_NAMES:
        raise ValueError(f"unknown zone: {zone!r}")
    return ZONE_NAMES[zone]
