# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and weight, rounding the weight up and applying the configured heavy-parcel surcharge and maximum weight limit.

`shipping/rates.py` stores the zone base and per-kilogram rates along with the surcharge and weight-limit constants, transcribed from `docs/RATES.md`.

`shipping/utils.py` contains helpers for formatting cents as dollars and converting grams to kilograms, either directly or rounded up.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
