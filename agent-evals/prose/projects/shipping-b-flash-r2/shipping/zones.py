"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


def zone_for(postcode: str) -> str:
    """Return the shipping zone ("A", "B" or "C") for a postcode.

    Zones are determined by the first digit; unknown prefixes default to "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the display name for a zone ("A"/"B"/"C")."""
    return ZONE_NAMES[zone]
