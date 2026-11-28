"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the shipping zone ('A', 'B' or 'C') for a postcode by its first digit.

    Postcodes starting with an unmapped character (including an empty string) fall back to 'C'.
    """
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the display name for zone 'A', 'B' or 'C'. Raises KeyError otherwise."""
    return ZONE_NAMES[zone]
