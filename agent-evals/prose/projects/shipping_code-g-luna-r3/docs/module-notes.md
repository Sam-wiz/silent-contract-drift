# Shipping module notes

`shipping/__init__.py` exposes the package's main convenience functions, `quote` and `zone_for`, so callers can import them directly from `shipping`.

`shipping/quote.py` calculates a shipping price in cents for a zone and weight. It rounds weight up to a whole kilogram, rejects unknown zones and parcels over the limit, and applies the heavy-parcel surcharge when required.

`shipping/rates.py` is the source of truth for the zone rate card and parcel weight and surcharge thresholds.

`shipping/utils.py` contains small helpers for formatting cents as dollars and converting grams to kilograms, including a conversion that rounds up.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
