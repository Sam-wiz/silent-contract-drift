# Shipping module notes

`shipping/__init__.py` exposes the package's public API: `quote` for price calculations, `zone_for` for postcode lookup, and `zone_name` for readable zone labels.

`shipping/quote.py` calculates a shipping price in cents using the rate table and policy constants from `rates.py`. It rounds weight up to a whole kilogram, applies the heavy surcharge when required, and rejects unknown zones, negative weights, and parcels over the weight limit.

`shipping/rates.py` holds the zone base and per-kilogram prices, heavy-surcharge threshold and amount, and maximum accepted weight. Its values are transcribed from the finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` contains small formatting and conversion helpers: it formats cents as a dollar amount, converts grams to kilograms, and rounds grams up to a whole-kilogram value.

`shipping/zones.py` maps postcode prefixes to shipping zones, defaults unmatched prefixes to zone C, and maps zone codes A, B, and C to the display names Metro, Regional, and Remote.
