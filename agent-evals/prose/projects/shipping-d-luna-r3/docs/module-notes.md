# Shipping modules

`shipping/__init__.py` exposes the package's main quote and postcode-to-zone lookup functions.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the configured rounding, surcharge, and weight limit.

`shipping/rates.py` stores the zone rate table and surcharge and maximum-weight constants transcribed from the rate card in `docs/RATES.md`.

`shipping/utils.py` provides helpers for formatting cents, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and zone codes to display names.
