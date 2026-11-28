# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions for convenient imports.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, using the rate data and weight rules defined in `shipping/rates.py`.

`shipping/rates.py` stores the zone base and per-kilogram rates, heavy-parcel surcharge, and maximum accepted weight transcribed from the Finance-owned rate card.

`shipping/utils.py` provides small helpers to format cents as dollars and convert grams to kilograms, including a rounded-up conversion.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to descriptive names.
