# Shipping module notes

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, so callers can import them directly from `shipping`.

`shipping/quote.py` calculates shipping prices in cents from a zone and weight, applying upward kilogram rounding, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` holds the rate card values from `docs/RATES.md`, including per-zone base and per-kilogram prices and the surcharge and weight thresholds.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, either directly or rounded up.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
