# Shipping module notes

`shipping/__init__.py` exposes the package's main public functions, `quote` and `zone_for`, so callers can import them directly from `shipping`.

`shipping/quote.py` validates a zone and parcel weight, rounds weight up to a whole kilogram, and calculates the shipping charge in cents using the published rate card.

`shipping/rates.py` stores the per-zone base and per-kilogram charges along with the heavy parcel surcharge and maximum accepted weight from `docs/RATES.md`.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, including a conversion that rounds up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
