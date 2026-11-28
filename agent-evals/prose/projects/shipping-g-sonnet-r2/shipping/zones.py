"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Return the human-readable name for a zone letter ('A' -> 'Metro').

    Raises ValueError for an unknown zone.
    """
    try:
        return ZONE_NAMES[zone]
    except KeyError:
        raise ValueError(f"unknown zone: {zone!r}") from None


def zone_for(postcode: str) -> str:
    """Return the zone letter for a postcode, by its first character.

    Unknown prefixes fall back to zone 'C'.
    """
    return PREFIX_ZONES.get(postcode[:1], "C")
