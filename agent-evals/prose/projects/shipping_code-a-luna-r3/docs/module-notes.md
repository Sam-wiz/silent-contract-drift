# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode lookup functions.

`shipping/quote.py` calculates shipping prices in cents using the rate card, rounding, surcharge, and weight-limit rules.

`shipping/rates.py` stores the zone prices and parcel weight thresholds that govern quotes.

`shipping/utils.py` provides weight conversion and dollar-formatting helpers.

`shipping/zones.py` maps postcode prefixes to shipping zones and zones to display names.
