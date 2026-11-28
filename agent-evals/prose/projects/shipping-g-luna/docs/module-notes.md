# Shipping module notes

`shipping/__init__.py` exposes the package's main convenience functions, `quote` and `zone_for`.

`shipping/rates.py` stores the rate card in cents, including the heavy-parcel surcharge and maximum accepted weight.

`shipping/quote.py` validates zone and weight inputs, rounds weight up to whole kilograms, and calculates the shipping price from the rate card.

`shipping/utils.py` provides helpers to format cents, convert grams to kilograms, and round gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
