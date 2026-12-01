"""Postcode and zone name lookups."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone for a postcode prefix, defaulting to C."""
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the name for a zone code or raise KeyError for an unknown code."""
    return ZONE_NAMES[zone]
