"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}
ZONE_NAMES = {"A": "Metro", "B": "Regional", "C": "Remote"}


def zone_for(postcode: str) -> str:
    """Return the shipping zone for a postcode, defaulting to zone C."""
    return PREFIX_ZONES.get(postcode[:1], "C")


def zone_name(zone: str) -> str:
    """Return the human-readable name for a shipping zone."""
    try:
        return ZONE_NAMES[zone]
    except KeyError:
        raise ValueError(f"unknown shipping zone: {zone!r}") from None
