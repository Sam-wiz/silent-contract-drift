# Shipping module notes

`shipping/__init__.py` exposes the package’s main `quote` and `zone_for` functions for convenient imports.

`shipping/quote.py` calculates shipping prices in cents using the rate table and weight rules from `shipping/rates.py`. It rounds weight up to a whole kilogram and rejects unknown zones, negative weights, and parcels above the maximum weight.

`shipping/rates.py` contains the zone base and per-kilogram rates, heavy-parcel surcharge, surcharge threshold, and maximum accepted weight transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as dollars, convert grams to kilograms, and round gram weights up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
