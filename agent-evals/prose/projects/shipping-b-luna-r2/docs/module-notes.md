# Shipping module notes

`shipping/__init__.py` exposes the package's public `quote` and `zone_for` functions for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and weight, applying kilogram rounding, the heavy-parcel surcharge, and the weight limit.

`shipping/rates.py` stores the per-zone base and per-kilogram rates, along with the heavy surcharge threshold and maximum accepted weight.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, either directly or rounded up.

`shipping/zones.py` maps postcode prefixes to zone codes and maps zone codes to display names.
