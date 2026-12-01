# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions so callers can import them directly from `shipping`.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying upward whole-kilogram rounding, the heavy-parcel surcharge, and the maximum-weight limit defined by the rate card.

`shipping/rates.py` holds the authoritative base rates and per-kilogram prices for each zone, along with the heavy-parcel threshold, surcharge, and maximum accepted weight.

`shipping/utils.py` provides helpers to format cents as a dollar amount and convert grams to kilograms, either precisely or rounded up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones, defaults unmatched postcodes to zone C, and supplies display names for zones A, B, and C.
