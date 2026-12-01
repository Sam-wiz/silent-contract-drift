# Shipping modules

`shipping/__init__.py` exposes the package's public quote and postcode-to-zone lookup functions.

`shipping/quote.py` calculates a parcel's shipping price in cents using the zone rate card, rounded-up kilogram weight, heavy-parcel surcharge, and maximum weight limit.

`shipping/rates.py` stores the base and per-kilogram rates for zones A, B, and C, plus the heavy surcharge and weight thresholds transcribed from the finance-owned rate card.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to zones and maps zone codes to their display names.
