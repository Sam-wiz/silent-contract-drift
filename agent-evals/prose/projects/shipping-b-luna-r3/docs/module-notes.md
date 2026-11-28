# Shipping module notes

`shipping/__init__.py` exposes the package's primary public helpers, `quote` and `zone_for`.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight. It rounds weight up to a whole kilogram, applies the rate card, adds the heavy-parcel surcharge when required, and rejects invalid zones or weights above the limit.

`shipping/rates.py` stores the zone base and per-kilogram rates, heavy surcharge and threshold, and maximum accepted weight transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as dollars, convert grams to kilograms, and round a grams-to-kilograms conversion up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names. Postcodes without a listed prefix default to zone C.
