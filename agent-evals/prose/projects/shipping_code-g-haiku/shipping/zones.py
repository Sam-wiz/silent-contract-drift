"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the display name for a zone: A -> "Metro", B -> "Regional", C -> "Remote".

    Raises ValueError for any other zone.
    """
    if zone not in ZONE_NAMES:
        raise ValueError(f"unknown zone: {zone!r}")
    return ZONE_NAMES[zone]


def zone_for(postcode: str) -> str:
    """Return the zone for a postcode, keyed on its first digit.

    Postcodes whose first character is not in PREFIX_ZONES, including an empty
    string, fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")
