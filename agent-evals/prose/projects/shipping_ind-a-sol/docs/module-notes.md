# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` for direct import from `shipping`.

## `shipping/quote.py`

`quote()` returns the shipping price in integer cents for a zone and parcel weight. It rounds the weight up for per-kilogram pricing, applies the heavy-parcel surcharge when the parcel exceeds the surcharge threshold, and raises `ValueError` above the weight limit.

## `shipping/rates.py`

`RATES` maps each zone to its base price and per-kilogram price in cents. The module also defines the surcharge amount, surcharge threshold, and maximum parcel weight from Finance’s [rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` maps the first character of a postcode to a zone and defaults to C for an unrecognized or empty prefix. `zone_name()` returns Metro for A, Regional for B, and Remote for C.
