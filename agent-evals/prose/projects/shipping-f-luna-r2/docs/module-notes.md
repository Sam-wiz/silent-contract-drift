# Shipping module notes

`shipping/__init__.py` exposes the package's public `quote` and `zone_for` functions.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the rate card's rounding, surcharge, and weight-limit rules.

`shipping/rates.py` holds the zone rate table and the surcharge and weight-limit constants transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers for formatting cents, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
