"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


def zone_for(postcode: str) -> str:
    """Return the zone letter for a postcode, by its first character.

    Unrecognised prefixes fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the display name for a zone letter ("Metro", "Regional" or "Remote").

    Raises KeyError for an unknown zone.
    """
    return ZONE_NAMES[zone]
