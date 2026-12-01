"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the zone code for a postcode, based on its first digit.

    Unmapped prefixes (including an empty postcode) fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Human-readable name for a zone code. Unknown zones raise KeyError."""
    return ZONE_NAMES[zone]
