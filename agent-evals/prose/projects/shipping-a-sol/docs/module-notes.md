# Shipping module notes

## `shipping/__init__.py`

Exposes `quote()` and `zone_for()` at the package level so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a price in cents by adding the zone's base rate to its per-kilogram rate times the weight rounded up. It adds a 500-cent surcharge above 15 kg and raises `ValueError` above 30 kg. `quote_many(parcels)` sums the individual quotes.

## `shipping/rates.py`

Stores each zone's base and per-kilogram rates in cents, along with the surcharge amount, surcharge threshold, and maximum parcel weight. [Finance's rate card](RATES.md) is the source of truth for these values.

## `shipping/utils.py`

`fmt()` renders cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` looks up a postcode's first character and defaults to zone C when no prefix matches. `zone_name()` returns Metro for A, Regional for B, and Remote for C.
