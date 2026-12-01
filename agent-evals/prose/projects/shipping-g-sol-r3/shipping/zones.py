"""Postcode and zone name lookups."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Look up the zone by postcode prefix, defaulting to C."""
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the name for a zone code, raising KeyError for unknown codes."""
    return ZONE_NAMES[zone]
