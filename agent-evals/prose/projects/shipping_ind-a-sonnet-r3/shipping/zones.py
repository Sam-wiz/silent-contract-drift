"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the display name for a zone; ValueError if the zone is unknown."""
    try:
        return ZONE_NAMES[zone]
    except KeyError:
        raise ValueError(f"unknown zone: {zone!r}") from None


def zone_for(postcode: str) -> str:
    """Return the zone ("A", "B" or "C") for a postcode, by its first digit.

    Unmapped prefixes fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")
