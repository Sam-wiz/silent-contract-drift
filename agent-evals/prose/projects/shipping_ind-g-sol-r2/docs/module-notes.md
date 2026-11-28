# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()`, `quote_many()`, and `zone_for()` for direct imports from `shipping`.

## `shipping/quote.py`

`quote()` takes a zone code and a parcel weight in kilograms and returns the price in integer cents. It rounds the weight up for the per-kilogram charge, applies the surcharge above the heavy-weight threshold, and raises `ValueError` above the weight limit. `quote_many()` sums the individual quotes for a list of parcels.

## `shipping/rates.py`

`RATES` maps each zone to its base price and per-kilogram price in cents. The module also defines the heavy-weight threshold, surcharge, and maximum parcel weight from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` uses the first character of a postcode to choose a zone and defaults to zone C. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
