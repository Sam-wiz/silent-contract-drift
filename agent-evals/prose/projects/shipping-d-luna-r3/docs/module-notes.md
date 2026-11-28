# Shipping module notes

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, so callers can import them directly from `shipping`.

`shipping/quote.py` calculates a shipping price in cents from a zone and weight. It rounds weight up to a whole kilogram, applies the rate card and heavy-parcel surcharge, and rejects unknown zones, negative weights, and parcels above the limit.

`shipping/rates.py` stores the zone base and per-kilogram rates, the heavy-parcel surcharge and threshold, and the maximum accepted parcel weight, transcribed from `docs/RATES.md`.

`shipping/utils.py` contains small formatting and weight-conversion helpers: it formats cents as dollars, converts grams to kilograms, and rounds gram weights up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and maps each code to its display name; postcodes without a listed prefix default to zone C.
