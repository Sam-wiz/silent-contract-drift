# Shipping module notes

`shipping/__init__.py` exposes the package's main public functions, `quote` and `zone_for`, for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, using the rate data and applying weight rounding, surcharge, and limit rules.

`shipping/rates.py` stores the rate card values and weight thresholds transcribed from `docs/RATES.md`.

`shipping/utils.py` provides small helpers for formatting cents as a dollar amount and converting grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
