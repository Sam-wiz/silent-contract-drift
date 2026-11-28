# Shipping modules

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the rounded-up weight, surcharge, and maximum-weight rules using the rate definitions.

`shipping/rates.py` stores the zone base and per-kilogram prices along with the heavy-parcel surcharge and maximum accepted weight, transcribed from the finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` contains small helpers to format cents as dollars and convert grams to kilograms, either directly or rounded up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and maps those codes to their display names.
