# Shipping module notes

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the configured rounding, surcharge, and weight limit.

`shipping/rates.py` holds the zone rate table and the heavy-parcel surcharge and maximum-weight constants, transcribed from the finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` provides small helpers to format cents as dollars and convert grams to kilograms, either exactly or rounded up.

`shipping/zones.py` maps postcode prefixes to shipping zones and zone codes to their display names.
