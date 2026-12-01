# Shipping module notes

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, for convenient imports.

`shipping/quote.py` calculates a shipping price in cents for a zone and parcel weight, applying upward kilogram rounding, surcharge rules, and the maximum weight limit.

`shipping/rates.py` stores the zone rate table and the surcharge and weight-limit constants derived from the authoritative rate card in `docs/RATES.md`.

`shipping/utils.py` provides helpers for formatting cents as dollars, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to human-readable names.
