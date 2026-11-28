# Shipping module notes

`shipping/__init__.py` exposes the package's main public functions, `quote` and `zone_for`.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the rate card, kilogram rounding, heavy surcharge, and maximum weight rule.

`shipping/rates.py` stores the zone rate table and the surcharge and weight limit constants derived from `docs/RATES.md`.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides display names for zones A, B, and C.

`shipping/utils.py` contains small helpers for formatting cents as dollars and converting weights from grams to kilograms, including a rounded-up conversion.
