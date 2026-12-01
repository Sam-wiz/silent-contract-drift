# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode-to-zone lookup functions.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the rate card's rounding, surcharge, and weight limit.

`shipping/rates.py` holds the finance-owned per-zone prices and the heavy-parcel and maximum-weight thresholds used by quotes.

`shipping/utils.py` provides helpers for formatting cents and converting grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and zone codes to display names.
