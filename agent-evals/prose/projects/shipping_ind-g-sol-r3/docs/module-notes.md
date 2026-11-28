# Shipping module notes

## `__init__.py`

The package initializer exposes `quote()` and `zone_for()` at the package level, so callers can import both directly from `shipping`.

## `quote.py`

`quote()` takes a zone code and a parcel weight in kilograms and returns the price in cents. It rounds weight up for the per-kilogram charge, adds the heavy surcharge above its threshold, and raises `ValueError` above the weight limit. `quote_many()` sums the individual quotes for a list of parcels.

## `rates.py`

`RATES` stores a base charge and a per-kilogram charge in cents for each zone. The module also stores the surcharge amount, surcharge threshold, and maximum parcel weight from [Finance’s rate card](RATES.md).

## `utils.py`

`fmt()` formats cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `zones.py`

`zone_for()` maps the first character of a postcode to a zone and defaults to C for unrecognized prefixes. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively, and raises `KeyError` for unknown codes.
