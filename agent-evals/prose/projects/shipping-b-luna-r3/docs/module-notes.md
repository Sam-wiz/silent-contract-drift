# Shipping module notes

`shipping/__init__.py` exposes the package’s main `quote` and `zone_for` functions, making them available directly from `shipping`.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight. It rounds weight up to whole kilograms, applies the heavy-parcel surcharge, and rejects unknown zones, negative weights, and parcels above the allowed limit.

`shipping/rates.py` contains the zone rate table and the heavy surcharge and weight thresholds. Its values are based on the finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as dollar strings, convert grams to kilograms, and convert grams to whole kilograms rounded up.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides display names for zones A, B, and C.
