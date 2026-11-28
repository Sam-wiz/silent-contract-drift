"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


def zone_for(postcode: str) -> str:
    """Return the shipping zone for a postcode, defaulting to 'C'."""
    return PREFIX_ZONES.get(postcode[:1], "C")


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the display name for a zone letter ('A', 'B' or 'C')."""
    return ZONE_NAMES[zone]
