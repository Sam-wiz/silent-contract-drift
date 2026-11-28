"""Postcode and zone name lookups."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone for the postcode prefix, defaulting to zone C."""
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the display name for a zone code, raising KeyError if unknown."""
    return ZONE_NAMES[zone]
