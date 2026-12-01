# Shipping module notes

`shipping/__init__.py` exposes the package's public `quote` and `zone_for` functions.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the rate card's rounding, surcharge, and weight limit.

`shipping/rates.py` stores the zone base rates, per-kilogram rates, heavy-parcel surcharge, and maximum accepted weight.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
