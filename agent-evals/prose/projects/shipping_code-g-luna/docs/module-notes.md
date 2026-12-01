# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the rate card's weight rounding, heavy-parcel surcharge, and maximum-weight limit.

`shipping/rates.py` is the finance-owned rate card, defining each zone's base and per-kilogram prices along with the surcharge threshold and maximum accepted weight.

`shipping/utils.py` contains small helpers to format cents as a dollar amount and convert grams to kilograms, with an additional conversion that rounds up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides a display name for each zone.
