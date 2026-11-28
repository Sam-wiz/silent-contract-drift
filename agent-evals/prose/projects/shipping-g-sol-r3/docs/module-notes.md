# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()`, `quote_many()`, and `zone_for()` so callers can import them directly from `shipping`.

## `shipping/quote.py`

`quote()` returns a price in cents by adding the zone's base charge to its per-kilogram rate multiplied by the weight rounded up. It adds 500 cents above 15 kg and raises `ValueError` above 30 kg. `quote_many()` sums the individual quotes for a list of parcels.

## `shipping/rates.py`

`RATES` maps each zone to its base charge in cents and its rate in cents per kilogram. The module also defines the surcharge amount, surcharge threshold, and maximum weight from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` looks up a zone using the first character of a postcode and defaults to C for unrecognized prefixes. `zone_name()` returns Metro, Regional, or Remote for A, B, or C, respectively.
