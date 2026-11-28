"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_name(zone: str) -> str:
    """Human-readable name for a zone letter. Raises ValueError if unknown."""
    try:
        return ZONE_NAMES[zone]
    except KeyError:
        raise ValueError("unknown zone: " + repr(zone)) from None


def zone_for(postcode: str) -> str:
    """Zone letter for a postcode, chosen by its first character.

    Unlisted prefixes (including an empty postcode) fall back to zone "C".
    """
    return PREFIX_ZONES.get(postcode[:1], "C")
