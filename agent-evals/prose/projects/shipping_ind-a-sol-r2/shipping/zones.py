"""Postcode to zone lookup and zone names."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Look up a zone by postcode prefix, defaulting to zone C."""
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the zone name, raising KeyError for an unknown code."""
    return ZONE_NAMES[zone]
