# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode lookup functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, rounding weight up and applying the heavy surcharge and weight limit.

`shipping/rates.py` holds the zone rate table and the surcharge and maximum-weight constants sourced from the finance-owned rate card.

`shipping/utils.py` provides helpers for formatting cents and converting grams to kilograms, with an option to round weight up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides human-readable names for zones A, B, and C.
