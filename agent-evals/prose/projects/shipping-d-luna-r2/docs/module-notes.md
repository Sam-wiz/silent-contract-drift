# Shipping module notes

`shipping/__init__.py` exposes the package’s primary `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping charges in cents from a zone and weight, including upward kilogram rounding, the heavy-parcel surcharge, and the maximum accepted weight.

`shipping/rates.py` stores the zone base rates, per-kilogram rates, surcharge amount and threshold, and weight limit transcribed from the finance-owned rate card.

`shipping/utils.py` provides helpers to format cents as a dollar amount, convert grams to kilograms, and round gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides the display name for each zone.
