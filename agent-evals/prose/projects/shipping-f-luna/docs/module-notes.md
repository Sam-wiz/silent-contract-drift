# Shipping modules

`shipping/__init__.py` exposes the package's public `quote` and `zone_for` functions so callers can import them directly from `shipping`.

`shipping/quote.py` calculates shipping charges in cents using the selected zone's rates, rounds weight up to whole kilograms, applies the heavy-parcel surcharge, and rejects invalid quotes.

`shipping/rates.py` stores the rate card values in cents for zones A, B, and C, along with the heavy surcharge and maximum accepted weight.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, either exactly or rounded up.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
