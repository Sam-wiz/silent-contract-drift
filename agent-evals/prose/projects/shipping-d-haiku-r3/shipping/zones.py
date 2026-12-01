"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone code (A, B or C) for a postcode, by its first digit.

    Postcodes starting with an unmapped character (6-9, or empty) fall back to C.
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Human-readable name for a zone code: A -> Metro, B -> Regional, C -> Remote.

    Raises ValueError for any other code.
    """
    if zone not in ZONE_NAMES:
        raise ValueError(f"unknown zone: {zone!r}")
    return ZONE_NAMES[zone]
