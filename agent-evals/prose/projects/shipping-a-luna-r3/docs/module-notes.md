# Shipping module notes

`shipping/__init__.py` exposes the package’s main quote and postcode-to-zone lookup functions for convenient imports.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying upward kilogram rounding, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` stores the zone rate table and surcharge and weight-limit constants transcribed from the Finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as a dollar string and convert grams to kilograms, either exactly or rounded up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides display names for the zone codes.
