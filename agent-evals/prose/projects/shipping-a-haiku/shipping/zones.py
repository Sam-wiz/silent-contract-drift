"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone code ("A", "B" or "C") for a postcode, keyed on its first digit.

    Unrecognised prefixes fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the display name for a zone code: "Metro", "Regional" or "Remote".

    Raises ValueError for an unknown zone code.
    """
    if zone not in ZONE_NAMES:
        raise ValueError(f"unknown zone: {zone!r}")
    return ZONE_NAMES[zone]
