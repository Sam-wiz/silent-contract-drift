# Shipping module notes

`shipping/__init__.py` exposes the package's public `quote` and `zone_for` functions.

`shipping/quote.py` calculates a shipping price in cents using the rate card, including rounded weight, the heavy parcel surcharge, and the maximum weight limit.

`shipping/rates.py` defines the finance-owned zone rates and the surcharge and weight limits used for quotes.

`shipping/utils.py` contains helpers for formatting cents, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
