# Shipping module notes

`shipping/__init__.py` exposes the package's main public helpers, `quote` and `zone_for`, at the package level.

`shipping/quote.py` calculates a shipping charge in cents from a zone and parcel weight, applying whole-kilogram rounding, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` stores the zone base rates, per-kilogram rates, surcharge amount and threshold, and maximum accepted weight taken from `docs/RATES.md`.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides display names for those zones.

`shipping/utils.py` provides helpers to format cents as dollars, convert grams to kilograms, and round gram weights up to whole kilograms.
