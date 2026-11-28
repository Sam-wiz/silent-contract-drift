# Shipping module notes

## `__init__.py`

The package initializer exposes `quote()` and `zone_for()` so storefront code can import both directly from `shipping`.

## `quote.py`

`quote()` takes a zone code and a parcel weight in kilograms and returns the price in cents. It rounds weight up for the per-kilogram charge, applies the heavy-parcel surcharge when due, and raises `ValueError` for parcels above the weight limit. `quote_many()` sums the quotes for a list of parcels.

## `rates.py`

This module stores the base and per-kilogram charges for each zone, the heavy-parcel threshold and surcharge, and the maximum parcel weight. Finance’s [rate card](RATES.md) is the source of truth for these values.

## `utils.py`

`fmt()` formats integer cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` performs the same conversion and rounds up to a whole kilogram.

## `zones.py`

`zone_for()` uses the first character of a postcode to select a zone and defaults to C when the prefix is unmapped. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
